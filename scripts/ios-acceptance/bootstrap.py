"""Applied only to an isolated copy of the native project, never shipping source."""

INJECT = """        #if DEBUG && targetEnvironment(simulator)
        guard let address = ProcessInfo.processInfo.environment["ZIA_ACCEPTANCE_URL"],
              let url = URL(string: address), url.host == "127.0.0.1" else {
            fatalError("Local simulator acceptance server required")
        }
        AppConfig.setAPIHostOverride(address)
        URLProtocol.registerClass(AcceptanceLocalProtocol.self)
        if ProcessInfo.processInfo.environment["ZIA_ACCEPTANCE_SIGNED_OUT"] == "1" {
            AppSession.shared.signOut()
        } else {
            guard let token = ProcessInfo.processInfo.environment["ZIA_ACCEPTANCE_TOKEN"] else {
                fatalError("Synthetic local session required")
            }
            guard let userId = Int(ProcessInfo.processInfo.environment["ZIA_ACCEPTANCE_USER_ID"] ?? "1"),
                  [1, 2].contains(userId) else {
                fatalError("Only fixture accounts are supported")
            }
            AppSession.shared.signIn(userId: userId, jwt: token)
        }
        #else
        fatalError("Acceptance bootstrap cannot run outside a debug simulator")
        #endif
"""

BLOCKER = """
private final class AcceptanceLocalProtocol: URLProtocol {
    override class func canInit(with request: URLRequest) -> Bool {
        guard let url = request.url, ["http", "https"].contains(url.scheme ?? "") else { return false }
        return url.host != "127.0.0.1" && url.host != "localhost"
    }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func startLoading() {
        client?.urlProtocol(self, didFailWithError: URLError(.notConnectedToInternet))
    }
    override func stopLoading() {}
}
"""
