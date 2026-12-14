import urllib.request
import json
import hashlib
import io
import os
import sys
import shutil
import platform
import zipfile
import tarfile

LATEST_RELEASE_URL = "https://api.github.com/repos/official-stockfish/Stockfish/releases/latest" #always points to the newest official stockfish release, so the download link never needs to be updated
USER_AGENT = "chess-analytica (github.com/frishberg/Chess-Analytica)"
STOCKFISH_FOLDER = os.path.join(os.path.expanduser("~"), ".chess_analytica", "stockfish") #where chess-analytica keeps the stockfish it downloads (ex. C:/Users/aron/.chess_analytica/stockfish)

def downloaded_engine_path(folder: str = None) :
    """
    Function that returns where the downloaded stockfish engine is kept (ex. C:/Users/aron/.chess_analytica/stockfish/stockfish.exe)
    """
    if (folder == None) :
        folder = STOCKFISH_FOLDER
    if (sys.platform == "win32") :
        return os.path.join(folder, "stockfish.exe")
    return os.path.join(folder, "stockfish")

def find_engine(engine_path: str = None, download: bool = None) :
    """
    Function that finds the stockfish engine, which is used to evaluate positions.  It looks in this order:
    1. engine_path, if it's given (if there's nothing there, it raises an error)
    2. the system PATH (which is where it ends up if you install it with winget, brew, apt, etc...)
    3. the folder where chess-analytica keeps the stockfish it downloads
    If stockfish isn't found anywhere, it offers to download it (refer to the download parameter)

    Parameters
    ----------
    engine_path : str
        the location of the stockfish engine (optional)
    download : bool
        what to do if stockfish isn't found.  True downloads it without asking, False never downloads it (an error is raised instead),
        and None (the default) asks in the command line.  If there's no command line to ask in (ex. a script running in the background), an error is raised instead

    Returns
    -------
    str
        the location of the stockfish engine
    """
    if (engine_path != None) :
        if (not os.path.isfile(engine_path)) : #isfile() so a folder doesn't count
            raise FileNotFoundError("No stockfish engine found at " + engine_path)
        return engine_path
    engine_path = shutil.which("stockfish") #looks for stockfish on the system PATH
    if (engine_path != None) :
        return engine_path
    if (os.path.isfile(downloaded_engine_path())) : #looks for a stockfish that chess-analytica downloaded before
        return downloaded_engine_path()
    if (download == None) :
        download = ask_to_download()
    if (download) :
        return download_stockfish()
    raise FileNotFoundError("No stockfish engine found.  To download it, run chess_analytica.download_stockfish() (or use evaluate(download=True)).  You can also install it yourself (https://stockfishchess.org/download/) and either add it to your PATH or pass its location in with engine_path")

def ask_to_download() :
    """
    Function that asks the user in the command line if they want to download stockfish.  Returns True if they say yes, and False if they say no.
    If the program isn't running in a command line (ex. a script running in the background, or a server), there's nobody to answer, so it returns False without asking
    """
    if (sys.stdin == None or not sys.stdin.isatty()) : #nobody can type an answer, so asking would freeze the program
        return False
    answer = input("Stockfish isn't installed, and it's needed to evaluate positions.  Download it now (about 80 MB)? [y/n] ")
    return answer.strip().lower() in ["y", "yes"]

def pick_release_file(files: list, system: str = None, machine: str = None) :
    """
    Function that picks which stockfish file to download for this computer, from the list of files in a stockfish release (ex. "stockfish-windows-x86-64-universal.zip")

    Parameters
    ----------
    files : list
        the files in the release, as given by the GitHub API (each one has a name, a download link, etc...)
    system : str
        the operating system (ex. "win32", "darwin", "linux").  Default is this computer's
    machine : str
        the type of processor (ex. "AMD64", "x86_64", "arm64").  Default is this computer's

    Returns
    -------
    dict
        the file to download
    """
    if (system == None) :
        system = sys.platform
    if (machine == None) :
        machine = platform.machine()
    machine = machine.lower()
    if (machine in ["amd64", "x86_64", "x64"]) :
        machine = "x86-64"
    elif (machine in ["arm64", "aarch64"]) :
        machine = "arm64"
    if (system == "win32") :
        start = "stockfish-windows-" + machine
    elif (system == "darwin") :
        start = "stockfish-macos-" #there's only one mac version, which works on both intel and apple processors
    elif (system.startswith("linux")) :
        start = "stockfish-linux-" + machine
    else :
        start = None
    if (start != None) :
        for file in files :
            if (file["name"].startswith(start) and "universal" in file["name"]) : #the universal version works on every processor of that type
                return file
    raise RuntimeError("Couldn't find a version of stockfish for this computer (" + system + ", " + machine + ").  Please download it yourself from https://stockfishchess.org/download/ and pass its location in with engine_path")

def download_stockfish(folder: str = None) :
    """
    Function that downloads the newest version of stockfish from its official GitHub page, and puts it in the folder where chess-analytica looks for it.
    After this, evaluate() finds it automatically, so it only needs to be done once.  It can also be used to update stockfish to the newest version

    Parameters
    ----------
    folder : str
        where to put stockfish.  Default is the .chess_analytica folder in your home folder (ex. C:/Users/aron/.chess_analytica/stockfish)

    Returns
    -------
    str
        the location of the downloaded stockfish engine
    """
    if (folder == None) :
        folder = STOCKFISH_FOLDER
    try :
        release = json.loads(read_url(LATEST_RELEASE_URL).decode())
    except OSError as error : #no internet, GitHub is down, etc...
        raise RuntimeError("Couldn't reach GitHub to download stockfish.  Please check your internet connection, or download it yourself from https://stockfishchess.org/download/") from error
    file = pick_release_file(release["assets"])
    print("Downloading stockfish (" + release["tag_name"] + ", " + file["name"] + ")...")
    data = read_url(file["browser_download_url"], True)
    if (file.get("digest") != None and file["digest"].startswith("sha256:")) : #GitHub gives a fingerprint of each file, which is used to make sure the download isn't broken or tampered with
        if (hashlib.sha256(data).hexdigest() != file["digest"][len("sha256:"):]) :
            raise RuntimeError("The stockfish download was broken (it doesn't match the file on GitHub), so it wasn't saved.  Please try again")
    engine = extract_engine(data, file["name"])
    os.makedirs(folder, exist_ok=True)
    engine_path = downloaded_engine_path(folder)
    f = open(engine_path, "wb")
    f.write(engine)
    f.close()
    if (sys.platform != "win32") :
        os.chmod(engine_path, 0o755) #on mac and linux, a file has to be marked as a program before it can be run
    print("Stockfish downloaded to " + engine_path)
    return engine_path

def read_url(url: str, show_progress: bool = False) :
    """
    Function that downloads the file at a given URL and returns it.  If show_progress is True, it prints how much has been downloaded so far
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response :
        size = int(response.headers.get("Content-Length") or 0)
        temp = []
        downloaded = 0
        while (True) :
            chunk = response.read(1024 * 1024) #reading 1 MB at a time, so the progress can be shown
            if (not chunk) :
                break
            temp.append(chunk)
            downloaded += len(chunk)
            if (show_progress and size > 0) :
                print("\r" + str(round(downloaded / size * 100)) + "%", end="")
        if (show_progress and size > 0) :
            print()
        return b"".join(temp)

def extract_engine(data: bytes, name: str) :
    """
    Function that takes out the stockfish program from a downloaded stockfish file (a .zip or a .tar), which also has stockfish's source code, readme, etc...
    The program has the same name as the downloaded file, without the .zip or .tar.gz (ex. "stockfish-windows-x86-64-universal.zip" has "stockfish-windows-x86-64-universal.exe")

    Parameters
    ----------
    data : bytes
        the downloaded file
    name : str
        the name of the downloaded file (ex. "stockfish-windows-x86-64-universal.zip")

    Returns
    -------
    bytes
        the stockfish program
    """
    program_name = name.split(".")[0] #ex. "stockfish-windows-x86-64-universal"
    if (name.endswith(".zip")) :
        archive = zipfile.ZipFile(io.BytesIO(data))
        for inside_name in archive.namelist() :
            if (os.path.basename(inside_name).split(".")[0] == program_name) : #only the name matters (not the folder), and only this one file is taken out
                return archive.read(inside_name)
    else :
        archive = tarfile.open(fileobj=io.BytesIO(data))
        for member in archive.getmembers() :
            if (member.isfile() and os.path.basename(member.name).split(".")[0] == program_name) :
                return archive.extractfile(member).read()
    raise RuntimeError("Couldn't find the stockfish program inside " + name + ".  Please download it yourself from https://stockfishchess.org/download/ and pass its location in with engine_path")
