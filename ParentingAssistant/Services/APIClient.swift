import Foundation

struct APIClient {
    var jwt: String?

    func makeRequest(path: String, method: String = "GET", body: Encodable? = nil) throws -> URLRequest {
        // Build URL correctly - don't use appendingPathComponent as it encodes query strings
        let baseURLString = AppConfig.baseURL.absoluteString
        let fullURLString = baseURLString + path

        guard let url = URL(string: fullURLString) else {
            throw NSError(domain: "APIClient", code: 400,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid URL: \(fullURLString)"])
        }

        var req = URLRequest(url: url)
        req.httpMethod = method
        if let jwt { req.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization") }
        if let body {
            req.httpBody = try JSONEncoder().encode(AnyEncodable(body))
            req.addValue("application/json", forHTTPHeaderField: "Content-Type")
        }
        return req
    }

    static func handleHTTP(_ resp: HTTPURLResponse, data: Data?) throws {
        if resp.statusCode == 401 {
            Task { @MainActor in AppSession.shared.signOut() }
            throw URLError(.userAuthenticationRequired)
        }
        if !(200..<300).contains(resp.statusCode) {
            let msg = data.flatMap { String(data: $0, encoding: .utf8) } ?? "HTTP \(resp.statusCode)"
            throw NSError(domain: "api", code: resp.statusCode, userInfo: [NSLocalizedDescriptionKey: msg])
        }
    }

    struct AnyEncodable: Encodable {
        private let _encode: (Encoder) throws -> Void
        init(_ encodable: Encodable) {
            _encode = encodable.encode
        }
        func encode(to encoder: Encoder) throws { try _encode(encoder) }
    }
}
