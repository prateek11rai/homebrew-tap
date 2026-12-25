class Mtkclient < Formula
  include Language::Python::Virtualenv

  desc "MediaTek flashing and partition backup tool (command-line only)"
  homepage "https://github.com/bkerler/mtkclient"
  url "https://github.com/bkerler/mtkclient/archive/refs/tags/v2.1.4.1.tar.gz"
  sha256 "f93853971b07652910947ab5824ba83faddca4b756a1190985723aac79a1be19"
  license "GPL-3.0-only"

  depends_on "libusb"
  depends_on "python@3.13"

  # The GUI dependencies (pyside6, shiboken6) are left out on purpose: only the CLI is installed.

  resource "colorama" do
    url "https://files.pythonhosted.org/packages/d8/53/6f443c9a4a8358a93a6792e2acffb9d9d5cb0a5cfd8802644b7b1c9a02e4/colorama-0.4.6.tar.gz"
    sha256 "08695f5cb7ed6e0531a20572697297273c47b8cae5a63ffc6d6ed5c201be6e44"
  end

  resource "mfusepy" do
    url "https://files.pythonhosted.org/packages/cb/0d/d2bb9376fceea6199ecf53d4c563d51128f08e730820029ba3b4190740e8/mfusepy-3.2.0.tar.gz"
    sha256 "5e149ef4ce22516996fce232251da7569c2b6bfd9e28b10a7503eae59d88b0d3"
  end

  resource "pycryptodome" do
    url "https://files.pythonhosted.org/packages/76/a3/89358ba8afd9d20f9cda7043c5ef26bbb69a563a5b068a9df9e51c2dc0de/pycryptodome-4.8.0.tar.gz"
    sha256 "5b3f2e89b0c2850ece98c8df35aac1b7b5fece17a48bf09b2cab04c64662c562"
  end

  resource "pycryptodomex" do
    url "https://files.pythonhosted.org/packages/f3/c2/f5855412372e47d635599a97c00cfcf9fc40accac9436a11bf9ded19f859/pycryptodomex-3.24.2.tar.gz"
    sha256 "e4dbc29e2575365d15e272f769329106277649aea081e2119cf43d66950f8f8f"
  end

  resource "pyserial" do
    url "https://files.pythonhosted.org/packages/1e/7d/ae3f0a63f41e4d2f6cb66a5b57197850f919f59e558159a4dd3a818f5082/pyserial-3.5.tar.gz"
    sha256 "3c77e014170dfffbd816e6ffc205e9842efb10be9f58ec16d3e8675b4925cddb"
  end

  resource "pyusb" do
    url "https://files.pythonhosted.org/packages/00/6b/ce3727395e52b7b76dfcf0c665e37d223b680b9becc60710d4bc08b7b7cb/pyusb-1.3.1.tar.gz"
    sha256 "3af070b607467c1c164f49d5b0caabe8ac78dbed9298d703a8dbf9df4052d17e"
  end

  def install
    virtualenv_install_with_resources
    rm bin/"mtk_gui"
  end

  test do
    assert_match "usage", shell_output("#{bin}/mtk --help")
  end
end
