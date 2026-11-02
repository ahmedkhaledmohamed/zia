import Foundation

enum SSEEvent: Equatable {
    case context([String: Any])
    case token(String)
    case toolCall([String: Any])
    case toolResult([String: Any])
    case final([String: Any])
    case refusal(String)
    case quotaExceeded(String)  // Monthly quota exceeded
    case done(Int)
    case error(String)
    case unauthorized       // NEW: map HTTP 401 to this signal
    case unknown(String, Data)

    static func == (lhs: SSEEvent, rhs: SSEEvent) -> Bool {
        switch (lhs, rhs) {
        case (.token(let a), .token(let b)): return a == b
        case (.refusal(let a), .refusal(let b)): return a == b
        case (.quotaExceeded(let a), .quotaExceeded(let b)): return a == b
        case (.done(let a), .done(let b)): return a == b
        case (.error(let a), .error(let b)): return a == b
        case (.unauthorized, .unauthorized): return true
        default: return false
        }
    }
}

final class SSEClient: NSObject, URLSessionDataDelegate {
    private var onEvent: ((SSEEvent) -> Void)?
    private var task: URLSessionDataTask?
    private var session: URLSession?
    private var isCancelled = false
    private var receivedTerminalEvent = false
    private var buffer = ""

    func cancel() {
        isCancelled = true
        task?.cancel()
        session?.invalidateAndCancel()
    }

    func postStream<T: Encodable>(path: String, body: T, jwt: String?, onEvent: @escaping (SSEEvent) -> Void) {
        self.onEvent = onEvent
        isCancelled = false
        receivedTerminalEvent = false
        buffer = ""

        func runOnce() {
            var req = URLRequest(url: AppConfig.baseURL.appendingPathComponent(path))
            req.httpMethod = "POST"
            req.addValue("application/json", forHTTPHeaderField: "Content-Type")
            req.addValue("text/event-stream", forHTTPHeaderField: "Accept")
            if let jwt { req.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization") }
            req.httpBody = try? JSONEncoder().encode(body)

            let config = URLSessionConfiguration.default
            config.timeoutIntervalForRequest = 300  // 5 min for SSE streams
            config.timeoutIntervalForResource = 600 // 10 min total
            let s = URLSession(configuration: config, delegate: self, delegateQueue: nil)
            self.session = s
            self.task = s.dataTask(with: req)
            self.task?.resume()
        }
        runOnce()
    }

    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive response: URLResponse, completionHandler: @escaping (URLSession.ResponseDisposition) -> Void) {
        guard session === self.session else {
            completionHandler(.cancel)
            return
        }
        if let http = response as? HTTPURLResponse {
            if http.statusCode == 401 {
                ErrorTracking.addBreadcrumb(category: "sse", message: "Stream returned 401")
                receivedTerminalEvent = true
                onEvent?(.unauthorized)
                completionHandler(.cancel)
                return
            }
            if http.statusCode >= 400 {
                ErrorTracking.addBreadcrumb(category: "sse", message: "Stream HTTP error", data: ["status": http.statusCode])
                receivedTerminalEvent = true
                onEvent?(.error("HTTP \(http.statusCode)"))
                completionHandler(.cancel)
                return
            }
        }
        completionHandler(.allow)
    }

    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        guard session === self.session,
              let text = String(data: data, encoding: .utf8) else { return }
        buffer += text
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
                handleEvent(ev, obj)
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
            receivedTerminalEvent = true
            onEvent?(.refusal(obj["data"] as? String ?? ""))
        case "quota_exceeded":
            let message = (obj["data"] as? [String: Any])?["message"] as? String ?? "Monthly quota exceeded"
            onEvent?(.quotaExceeded(message))
            cancel()
        case "done":
            let ms = (obj["elapsed_ms"] as? NSNumber)?.intValue ?? 0
            onEvent?(.done(ms))
            cancel()
        default:
            if let data = try? JSONSerialization.data(withJSONObject: obj) {
                onEvent?(.unknown(ev, data))
            }
        }
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        guard session === self.session, !isCancelled, !receivedTerminalEvent else { return }
        receivedTerminalEvent = true
        if let error {
            ErrorTracking.addBreadcrumb(category: "sse", message: "Stream connection error", data: ["error": error.localizedDescription])
            ErrorTracking.captureError(error, context: ["source": "SSEClient"])
            onEvent?(.error(error.localizedDescription))
        } else {
            onEvent?(.error("The response ended before it finished. Please try again."))
        }
    }
}
