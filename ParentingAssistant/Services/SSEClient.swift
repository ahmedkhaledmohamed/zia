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

    func postStream<T: Encodable>(path: String, body: T, jwt: String?, onEvent: @escaping (SSEEvent) -> Void) {
        self.onEvent = onEvent
        var req = URLRequest(url: AppConfig.baseURL.appendingPathComponent(path))
        req.httpMethod = "POST"
        req.addValue("application/json", forHTTPHeaderField: "Content-Type")
        req.addValue("text/event-stream", forHTTPHeaderField: "Accept")
        if let jwt { req.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization") }
        req.httpBody = try? JSONEncoder().encode(body)

        let session = URLSession(configuration: .default, delegate: self, delegateQueue: nil)
        let task = session.dataTask(with: req)
        task.resume()
    }

    // Basic EventSource parsing: expect lines like: data: {...}
    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        guard let text = String(data: data, encoding: .utf8) else { return }
        // Split by "data:" segments
        for line in text.split(separator: "\n") where line.hasPrefix("data:") {
            let jsonText = line.dropFirst(5).trimmingCharacters(in: .whitespaces)
            guard let d = jsonText.data(using: .utf8) else { continue }
            if let obj = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
               let ev = obj["event"] as? String {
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
                    onEvent?(.unknown(ev, d))
                }
            }
        }
    }
}
