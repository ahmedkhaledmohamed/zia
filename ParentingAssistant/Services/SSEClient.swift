import Foundation

enum SSEEvent: Equatable {
    case context([String: Any])
    case token(String)
    case toolCall([String: Any])
    case toolResult([String: Any])
    case final([String: Any])
    case refusal(String)
    case done(Int)
    case unknown(String, Data)

    static func == (lhs: SSEEvent, rhs: SSEEvent) -> Bool {
        switch (lhs, rhs) {
        case (.token(let a), .token(let b)): return a == b
        case (.refusal(let a), .refusal(let b)): return a == b
        case (.done(let a), .done(let b)): return a == b
        default: return false
        }
    }
}

final class SSEClient: NSObject, URLSessionDataDelegate {
    private var onEvent: ((SSEEvent) -> Void)?
    private var buffer = ""

    func postStream<T: Encodable>(path: String, body: T, jwt: String?, onEvent: @escaping (SSEEvent) -> Void) {
        self.onEvent = onEvent
        self.buffer = ""
        var req = URLRequest(url: AppConfig.baseURL.appendingPathComponent(path))
        req.httpMethod = "POST"
        req.addValue("application/json", forHTTPHeaderField: "Content-Type")
        req.addValue("text/event-stream", forHTTPHeaderField: "Accept")
        if let jwt { req.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization") }
        req.httpBody = try? JSONEncoder().encode(body)

        print("[SSEClient] Starting stream to \(req.url?.absoluteString ?? "")")
        print("[SSEClient] Body: \(String(data: req.httpBody ?? Data(), encoding: .utf8) ?? "")")

        let session = URLSession(configuration: .default, delegate: self, delegateQueue: nil)
        let task = session.dataTask(with: req)
        task.resume()
    }

    // Parse SSE format: our backend sends raw JSON objects, not proper SSE format
    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        guard let text = String(data: data, encoding: .utf8) else {
            print("[SSEClient] Failed to decode data as UTF-8")
            return
        }

        buffer += text
        print("[SSEClient] Received chunk: \(text.prefix(200))...")

        // Backend sends concatenated JSON objects like: {...}{...}{...}
        // We need to split them and parse individually
        parseBuffer()
    }

    private func parseBuffer() {
        var startIndex = buffer.startIndex

        while startIndex < buffer.endIndex {
            // Skip whitespace
            while startIndex < buffer.endIndex && buffer[startIndex].isWhitespace {
                startIndex = buffer.index(after: startIndex)
            }

            guard startIndex < buffer.endIndex, buffer[startIndex] == "{" else { break }

            // Find matching closing brace
            var depth = 0
            var currentIndex = startIndex
            var foundEnd = false

            while currentIndex < buffer.endIndex {
                let char = buffer[currentIndex]
                if char == "{" {
                    depth += 1
                } else if char == "}" {
                    depth -= 1
                    if depth == 0 {
                        foundEnd = true
                        currentIndex = buffer.index(after: currentIndex)
                        break
                    }
                }
                currentIndex = buffer.index(after: currentIndex)
            }

            if !foundEnd { break }  // Incomplete JSON, wait for more data

            // Extract and parse JSON object
            let jsonString = String(buffer[startIndex..<currentIndex])
            if let jsonData = jsonString.data(using: .utf8),
               let obj = try? JSONSerialization.jsonObject(with: jsonData) as? [String: Any],
               let ev = obj["event"] as? String {
                print("[SSEClient] Parsed event: \(ev)")
                handleEvent(ev, obj)
            } else {
                print("[SSEClient] Failed to parse JSON: \(jsonString.prefix(100))")
            }

            startIndex = currentIndex
        }

        // Remove processed part from buffer
        if startIndex > buffer.startIndex {
            buffer.removeSubrange(buffer.startIndex..<startIndex)
        }
    }

    private func handleEvent(_ ev: String, _ obj: [String: Any]) {
        switch ev {
        case "context":
            onEvent?(.context(obj["data"] as? [String: Any] ?? [:]))
        case "token":
            onEvent?(.token(obj["data"] as? String ?? ""))
        case "tool_call":
            onEvent?(.toolCall(obj["data"] as? [String: Any] ?? [:]))
        case "tool_result":
            onEvent?(.toolResult(obj["data"] as? [String: Any] ?? [:]))
        case "final":
            onEvent?(.final(obj["data"] as? [String: Any] ?? [:]))
        case "refusal":
            onEvent?(.refusal(obj["data"] as? String ?? ""))
        case "done":
            let ms = (obj["elapsed_ms"] as? NSNumber)?.intValue ?? 0
            onEvent?(.done(ms))
        default:
            if let data = try? JSONSerialization.data(withJSONObject: obj) {
                onEvent?(.unknown(ev, data))
            }
        }
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        if let error = error {
            print("[SSEClient] Stream completed with error: \(error.localizedDescription)")
        } else {
            print("[SSEClient] Stream completed successfully")
        }
    }
}
