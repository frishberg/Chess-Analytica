import sys
from . import board
from . import profile
from . import chessdotcom
from . import lichess
from . import stockfish
from .board import Board
from .profile import BaseProfile
from .chessdotcom import ChessDotComProfile
from .lichess import LichessProfile
from .stockfish import download_stockfish

#old names, so code written for older versions of chess-analytica still works
#ex. "Profile("aronfrish")", "from chess_analytica import ChessDotCom" and "from chess_analytica.ChessDotCom import Profile"
Profile = ChessDotComProfile
ChessDotCom = chessdotcom
sys.modules[__name__ + ".ChessDotCom"] = chessdotcom #the files used to be called ChessDotCom.py and Board.py
sys.modules[__name__ + ".Board"] = board
