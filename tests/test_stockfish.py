import unittest
import io
import os
import json
import hashlib
import zipfile
import tarfile
import tempfile
from unittest.mock import patch
from chess_analytica import stockfish, download_stockfish
from chess_analytica.stockfish import find_engine, pick_release_file, extract_engine

#the files in a real stockfish release (sf_19), so the right one can be picked for each computer
RELEASE_NAMES = ["stockfish-android-arm64-universal.tar.gz", "stockfish-android-armv7-neon.tar.gz", "stockfish-linux-arm64-universal.tar.gz", "stockfish-linux-riscv64-universal.tar.gz",
                 "stockfish-linux-x86-64-universal.tar.gz", "stockfish-macos-universal.tar.gz", "stockfish-windows-arm64-universal.zip", "stockfish-windows-x86-64-universal.zip"]
RELEASE_FILES = [{"name": name, "browser_download_url": "https://example.com/" + name} for name in RELEASE_NAMES]
FAKE_PROGRAM = b"this is the stockfish program"

def make_zip(name: str) :
    """
    Makes a fake stockfish .zip, set up the same way as the real one (a stockfish folder with the program, the source code, a readme, etc...)
    """
    data = io.BytesIO()
    archive = zipfile.ZipFile(data, "w")
    archive.writestr("stockfish/README.md", "readme")
    archive.writestr("stockfish/src/main.cpp", "source code")
    archive.writestr("stockfish/" + name.split(".")[0] + ".exe", FAKE_PROGRAM)
    archive.close()
    return data.getvalue()

def make_tar(name: str) :
    """
    Makes a fake stockfish .tar.gz, set up the same way as the real one
    """
    data = io.BytesIO()
    archive = tarfile.open(fileobj=data, mode="w:gz")
    for inside_name, content in [("stockfish/README.md", b"readme"), ("stockfish/" + name.split(".")[0], FAKE_PROGRAM)] :
        info = tarfile.TarInfo(inside_name)
        info.size = len(content)
        archive.addfile(info, io.BytesIO(content))
    archive.close()
    return data.getvalue()

class FakeGitHub :
    """
    Stands in for GitHub, so the download can be tested without the internet.  It gives the release info, and then the file
    """
    def __init__(self, data: bytes, digest: str = None) :
        self.data = data
        self.digest = digest
        self.urls = []

    def read_url(self, url: str, show_progress: bool = False) :
        self.urls.append(url)
        if (url == stockfish.LATEST_RELEASE_URL) :
            files = [dict(file) for file in RELEASE_FILES]
            for file in files :
                file["digest"] = self.digest
            return json.dumps({"tag_name": "sf_19", "assets": files}).encode()
        return self.data


class PickFileTesting(unittest.TestCase):

    def test_windows(self) :
        self.assertEqual(pick_release_file(RELEASE_FILES, "win32", "AMD64")["name"], "stockfish-windows-x86-64-universal.zip")
        self.assertEqual(pick_release_file(RELEASE_FILES, "win32", "ARM64")["name"], "stockfish-windows-arm64-universal.zip")

    def test_mac(self) :
        self.assertEqual(pick_release_file(RELEASE_FILES, "darwin", "arm64")["name"], "stockfish-macos-universal.tar.gz") #apple processors
        self.assertEqual(pick_release_file(RELEASE_FILES, "darwin", "x86_64")["name"], "stockfish-macos-universal.tar.gz") #intel processors

    def test_linux(self) :
        self.assertEqual(pick_release_file(RELEASE_FILES, "linux", "x86_64")["name"], "stockfish-linux-x86-64-universal.tar.gz")
        self.assertEqual(pick_release_file(RELEASE_FILES, "linux", "aarch64")["name"], "stockfish-linux-arm64-universal.tar.gz")

    def test_no_version_for_this_computer(self) :
        self.assertRaises(RuntimeError, pick_release_file, RELEASE_FILES, "freebsd", "x86_64")
        self.assertRaises(RuntimeError, pick_release_file, RELEASE_FILES, "linux", "mips")
        self.assertRaises(RuntimeError, pick_release_file, [], "win32", "AMD64") #if stockfish ever renames its files

    def test_extract(self) :
        self.assertEqual(extract_engine(make_zip("stockfish-windows-x86-64-universal.zip"), "stockfish-windows-x86-64-universal.zip"), FAKE_PROGRAM)
        self.assertEqual(extract_engine(make_tar("stockfish-linux-x86-64-universal.tar.gz"), "stockfish-linux-x86-64-universal.tar.gz"), FAKE_PROGRAM)
        self.assertRaises(RuntimeError, extract_engine, make_zip("something-else.zip"), "stockfish-windows-x86-64-universal.zip") #the program isn't in there


class DownloadTesting(unittest.TestCase):

    def setUp(self) :
        self.folder = tempfile.TemporaryDirectory()
        self.name = pick_release_file(RELEASE_FILES)["name"] #the file this computer would download

    def tearDown(self) :
        self.folder.cleanup()

    def fake_data(self) :
        if (self.name.endswith(".zip")) :
            return make_zip(self.name)
        return make_tar(self.name)

    def test_download(self) :
        data = self.fake_data()
        github = FakeGitHub(data, "sha256:" + hashlib.sha256(data).hexdigest())
        with patch("chess_analytica.stockfish.read_url", github.read_url), patch("builtins.print") :
            engine_path = download_stockfish(self.folder.name)
        self.assertEqual(engine_path, stockfish.downloaded_engine_path(self.folder.name))
        f = open(engine_path, "rb")
        self.assertEqual(f.read(), FAKE_PROGRAM) #only the program is saved, not the source code, readme, etc...
        f.close()
        self.assertEqual(os.listdir(self.folder.name), [os.path.basename(engine_path)])
        self.assertEqual(github.urls, [stockfish.LATEST_RELEASE_URL, "https://example.com/" + self.name]) #always asks GitHub for the latest version first

    def test_broken_download(self) :
        github = FakeGitHub(self.fake_data(), "sha256:" + "0" * 64) #the fingerprint doesn't match, so the download is broken
        with patch("chess_analytica.stockfish.read_url", github.read_url), patch("builtins.print") :
            self.assertRaises(RuntimeError, download_stockfish, self.folder.name)
        self.assertFalse(os.path.exists(stockfish.downloaded_engine_path(self.folder.name))) #nothing is saved

    def test_no_internet(self) :
        with patch("chess_analytica.stockfish.read_url", side_effect=OSError("no internet")) :
            self.assertRaises(RuntimeError, download_stockfish, self.folder.name)


class FindEngineTesting(unittest.TestCase):
    """
    Tests the order that find_engine() looks in: engine_path, then the PATH, then the downloaded stockfish, then it offers to download
    """

    def setUp(self) :
        self.folder = tempfile.TemporaryDirectory()
        self.folder_patch = patch("chess_analytica.stockfish.STOCKFISH_FOLDER", self.folder.name) #so this computer's real stockfish isn't used
        self.which_patch = patch("chess_analytica.stockfish.shutil.which", return_value=None) #stockfish isn't on the PATH
        self.folder_patch.start()
        self.which_patch.start()

    def tearDown(self) :
        self.folder_patch.stop()
        self.which_patch.stop()
        self.folder.cleanup()

    def save_fake_engine(self) :
        f = open(stockfish.downloaded_engine_path(), "w")
        f.write("fake")
        f.close()

    def test_engine_path(self) :
        self.save_fake_engine()
        self.assertEqual(find_engine(stockfish.downloaded_engine_path()), stockfish.downloaded_engine_path())
        self.assertRaises(FileNotFoundError, find_engine, "not/a/real/stockfish.exe") #given a path that's wrong, it never looks anywhere else
        self.assertRaises(FileNotFoundError, find_engine, self.folder.name) #a folder

    def test_path_comes_before_download(self) :
        self.save_fake_engine()
        with patch("chess_analytica.stockfish.shutil.which", return_value="C:/stockfish.exe") :
            self.assertEqual(find_engine(), "C:/stockfish.exe")

    def test_downloaded_engine(self) :
        self.save_fake_engine()
        with patch("chess_analytica.stockfish.download_stockfish", side_effect=Exception("shouldn't download again")) :
            self.assertEqual(find_engine(), stockfish.downloaded_engine_path())

    def test_asks_and_user_says_yes(self) :
        with patch("sys.stdin") as stdin, patch("builtins.input", return_value=" Y ") as ask, patch("chess_analytica.stockfish.download_stockfish", return_value="downloaded") :
            stdin.isatty.return_value = True
            self.assertEqual(find_engine(), "downloaded")
            self.assertEqual(ask.call_count, 1)

    def test_asks_and_user_says_no(self) :
        with patch("sys.stdin") as stdin, patch("builtins.input", return_value="n"), patch("chess_analytica.stockfish.download_stockfish") as download :
            stdin.isatty.return_value = True
            self.assertRaises(FileNotFoundError, find_engine)
            self.assertEqual(download.call_count, 0)

    def test_doesnt_ask_without_command_line(self) :
        with patch("sys.stdin") as stdin, patch("builtins.input") as ask, patch("chess_analytica.stockfish.download_stockfish") as download :
            stdin.isatty.return_value = False #ex. a script running in the background
            self.assertRaises(FileNotFoundError, find_engine)
            self.assertEqual(ask.call_count, 0) #asking would freeze the program, since nobody can answer
            self.assertEqual(download.call_count, 0)
        with patch("sys.stdin", None), patch("builtins.input") as ask : #some programs have no stdin at all
            self.assertRaises(FileNotFoundError, find_engine)
            self.assertEqual(ask.call_count, 0)

    def test_download_true_and_false(self) :
        with patch("builtins.input") as ask, patch("chess_analytica.stockfish.download_stockfish", return_value="downloaded") as download :
            self.assertEqual(find_engine(download=True), "downloaded") #downloads without asking
            self.assertRaises(FileNotFoundError, find_engine, None, False) #never downloads
            self.assertEqual(ask.call_count, 0)
            self.assertEqual(download.call_count, 1)

    def test_evaluate_passes_download_through(self) :
        from chess_analytica import Board
        with patch("chess_analytica.stockfish.download_stockfish", side_effect=RuntimeError("download was called")) :
            self.assertRaises(RuntimeError, Board("1. e4 *").evaluate, 15, None, True)
            self.assertRaises(FileNotFoundError, Board("1. e4 *").evaluate, 15, None, False)
            self.assertRaises(RuntimeError, Board("1. e4 *").evaluate_game, 12, None, True)

if __name__ == '__main__':
    unittest.main()
