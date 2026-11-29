cask "ytmdesktop" do
  arch arm: "arm64", intel: "x64"

  version "2.1.0"
  sha256 arm:   "3934423c37cb1a71296dd31cea9c7db9cf304c1b5726c467fc78fb6bf4cea1e2",
         intel: "ec445b87b8f18e34e2932fbbe6bdf42340ea4ce3f14536618ba9b2218e4bab1c"

  url "https://github.com/ytmdesktop/ytmdesktop/releases/download/v#{version}/YouTube.Music.Desktop.App-darwin-#{arch}-#{version}.zip"
  name "YouTube Music Desktop App"
  desc "Desktop client for YouTube Music"
  homepage "https://ytmdesktop.github.io/"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: :ventura

  app "YouTube Music Desktop App.app"

  # Upstream ships the app unnotarised; clear quarantine so Gatekeeper lets it open.
  postflight_steps do
    run "/usr/bin/xattr",
        args:           ["-dr", "com.apple.quarantine", "{{appdir}}/YouTube Music Desktop App.app"],
        writable_paths: ["YouTube Music Desktop App.app"],
        writable_base:  :appdir
  end

  zap trash: [
    "~/Library/Application Support/YouTube Music Desktop App",
    "~/Library/Logs/YouTube Music Desktop App",
    "~/Library/Preferences/com.electron.youtube-music-desktop-app.plist",
    "~/Library/Saved Application State/com.electron.youtube-music-desktop-app.savedState",
  ]

  caveats <<~EOS
    #{token} is not notarised by its developers. This cask removes the
    com.apple.quarantine attribute from the installed app so it opens
    without a Gatekeeper prompt.
  EOS
end
