from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "skills/ios-security-expert/references/credential-storage-patterns.md"


class CredentialExamplesTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift is required to run the published example")
    def test_oauth_helpers(self):
        source = REFERENCE.read_text()
        example = re.search(r"```swift\n(import Foundation\n\nenum OAuthWire \{.*?\n)\x60{3}", source, re.S)
        self.assertIsNotNone(example, "OAuth wire helper must be a runnable Swift example")
        checks = r"""
func requireRejection(_ url: String) {
    do {
        _ = try OAuthWire.authorizationCode(
            callback: URL(string: url)!, redirect: URL(string: "test://callback")!,
            expectedState: "expected"
        )
        fatalError("Invalid callback was accepted")
    } catch {}
}
requireRejection("test://callback?code=a")
requireRejection("test://callback?code=a&state=wrong")
requireRejection("test://callback?code=a&state=expected&state=expected")
requireRejection("test://different?code=a&state=expected")
requireRejection("test://callback?code=a&code=b&state=expected")
requireRejection("test://callback?code=a&error=access_denied&state=expected")
let code = try OAuthWire.authorizationCode(
    callback: URL(string: "test://callback?code=a&state=expected")!,
    redirect: URL(string: "test://callback")!, expectedState: "expected"
)
precondition(code == "a")
precondition(String(decoding: OAuthWire.formBody([("token", "a+b &é")]), as: UTF8.self)
    == "token=a%2Bb+%26%C3%A9")
do {
    _ = try OAuthWire.decodeTokens(Data(#"{"access_token":123}"#.utf8))
    fatalError("Malformed response was accepted")
} catch {}
let token = try OAuthWire.decodeTokens(
    Data(#"{"access_token":"fixture","token_type":"Bearer","expires_in":60}"#.utf8)
)
precondition(token.accessToken == "fixture" && token.refreshToken == nil)
"""
        self.run_swift(example.group(1) + checks)

    def run_swift(self, source):
        with tempfile.TemporaryDirectory() as work:
            script = Path(work) / "example.swift"
            script.write_text(source)
            result = subprocess.run(
                ["swift", "-module-cache-path", str(Path(work) / "modules"), str(script)],
                capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_refresh_uses_existing_save_path(self):
        source = REFERENCE.read_text()
        refresh = source.split("### Refresh Coordinator", 1)[1].split("## Runtime API", 1)[0]
        self.assertIn('try await keychain.save(account: "oauth_tokens", data:', refresh)
        self.assertNotIn("as!", refresh)
        self.assertNotIn("atomicTokenUpdate", source)

    @unittest.skipUnless(shutil.which("swift"), "Swift is required to run the published example")
    def test_failed_update_preserves_existing_item(self):
        source = REFERENCE.read_text()
        save = re.search(r"    public func save\(account: String, data: Data\) throws \{.*?\n    \}", source, re.S)
        self.assertIsNotNone(save)
        # Run the published method with a deterministic Security.framework test double.
        harness = """
import Foundation
typealias CFString = String
typealias CFDictionary = [String: Any]
let kSecAttrAccessible = "accessible"
let kSecValueData = "data"
let errSecItemNotFound = -25300
let errSecSuccess = 0
struct Store {
    enum KeychainError: Error { case unexpectedStatus(Int) }
    let accessibility = "fixture-policy"
    func baseQuery(account: String) -> [String: Any] { ["account": account] }
    func SecItemUpdate(_ query: CFDictionary, _ attributes: CFDictionary) -> Int {
        precondition(query["account"] as? String == "fixture")
        precondition(attributes[kSecValueData] as? Data == Data([2]))
        return -25308
    }
    func SecItemAdd(_ query: CFDictionary, _ result: Any?) -> Int {
        fatalError("Failed update attempted an insertion")
    }
    func SecItemDelete(_ query: CFDictionary) -> Int {
        fatalError("Failed update attempted a deletion")
    }
"""
        checks = """
}
do {
    try Store().save(account: "fixture", data: Data([2]))
    fatalError("Failed update was ignored")
} catch Store.KeychainError.unexpectedStatus(-25308) {}
"""
        self.run_swift(harness + save.group() + checks)
