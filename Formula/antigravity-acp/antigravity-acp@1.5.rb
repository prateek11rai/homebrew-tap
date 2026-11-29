class AntigravityAcpAT15 < Formula
  desc "Antigravity Agent Client Protocol (ACP) server (1.5 branch)"
  homepage "https://antigravity.google"
  version "1.5.0"

  keg_only :versioned_formula

  on_macos do
    on_arm do
      url "https://dl.google.com/agy-extensions/releases/macos/agy-acp-server-1.5.0-darwin-arm64.zip"
      sha256 "c82ecb4ef476bfc35cbe5b2745cdddef873b99c9f5bd7fd11e5ca1fc1667a3fc"
    end
    on_intel do
      url "https://dl.google.com/agy-extensions/releases/macos/agy-acp-server-1.5.0-darwin-x86_64.zip"
      sha256 "86a94e33b25d4a38ff30526ad844546860aa9ed98698498d9e87d30eb794426e"
    end
  end
  on_linux do
    on_arm do
      url "https://dl.google.com/agy-extensions/releases/linux/agy-acp-server-1.5.0-linux-arm64.zip"
      sha256 "1e184f439477b54138e94440056b26a78c0a8075a8fd2ffda637ec31267c6459"
    end
    on_intel do
      url "https://dl.google.com/agy-extensions/releases/linux/agy-acp-server-1.5.0-linux-x86_64.zip"
      sha256 "36f373e8948edf1727b39c7d62b5722d6a4474bdfd72b04ad3d6def571808c9f"
    end
  end

  def install
    bin.install "agy_acp_server.par"
    bin.install "localharness_external"
  end

  test do
    assert_path_exists bin/"agy_acp_server.par"
    assert_path_exists bin/"localharness_external"
  end
end
