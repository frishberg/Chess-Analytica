import chess.pgn
import chess.engine
import io
import datetime
from .stockfish import find_engine

def get_header(headers, name: str) :
    """
    Function that returns the value of a header in a PGN (ex. "WhiteElo" -> "719").  If the header is missing, or is just a placeholder
    (PGNs use "?" and "????.??.??" to mark unknown info), it returns None instead

    Parameters
    ----------
    headers : chess.pgn.Headers
        the headers of the game (game.headers)
    name : str
        the name of the header (ex. "Date", "White", "WhiteElo", ...)

    Returns
    -------
    str
        the value of the header, or None if it's missing
    """
    value = headers.get(name)
    if (value == None or value.strip("?.") == "") : #placeholders like "?" and "????.??.??" are made up of only ?s and .s
        return None
    return value

def retrieve_info(game: chess.pgn.Game) :
    """
    Function that takes in the game (created by chess.pgn.read_game) and extracts info about the game from its headers, including the date, white player, black elo, time control, etc...
    Chess.com PGNs have all of these headers, but PGNs from other places might not.  Any info that's missing is set to None (ex. a lichess PGN has no Link)

    Parameters
    ----------
    game : chess.pgn.Game
        the game object, created by chess.pgn.read_game from the PGN of the game

    Returns
    -------
    date : str
        the date of the game
    white_player : str
        the white player of the game
    black_player : str
        the black player of the game
    white_elo : int
        the elo of the white player
    black_elo : int
        the elo of the black player
    time_control : str
        the time restriction of the game (ex. 10 minute rapid game or 600 seconds)
    termination : str
        how the game ended (ex. aronfrish won by resignation)
    start_time : str
        the UTC start time of the game (ex. 8:34:58)
    end_time : str
        the UTC end time of the game (ex. 8:36:15)
    link : str
        the link to the game (on chess.com or lichess)
    time_length : int
        the length of the game in seconds
    eco : str
        the ECO code of the opening, which is a short code that every opening has (ex. C50)
    opening : str
        the name of the opening, according to chess.com or lichess (ex. Giuoco Piano Game Giuoco Pianissimo Variation)

    """
    headers = game.headers
    date = get_header(headers, "Date")
    white_player = get_header(headers, "White")
    black_player = get_header(headers, "Black")
    white_elo = get_header(headers, "WhiteElo")
    black_elo = get_header(headers, "BlackElo")
    time_control = get_header(headers, "TimeControl")
    termination = get_header(headers, "Termination")
    start_time = get_header(headers, "StartTime")
    end_time = get_header(headers, "EndTime")
    link = get_header(headers, "Link") #chess.com puts the link to the game here
    if (link == None and get_header(headers, "Site") != None and get_header(headers, "Site").startswith("http")) :
        link = get_header(headers, "Site") #lichess puts the link to the game in Site instead
    eco = get_header(headers, "ECO")
    opening = get_header(headers, "Opening") #lichess gives the name of the opening directly
    if (opening == None and get_header(headers, "ECOUrl") != None) :
        opening = get_header(headers, "ECOUrl").split("/")[-1].replace("-", " ") #chess.com gives a link to the opening instead, so we take the name from the end of it (ex. https://www.chess.com/openings/Italian-Game -> Italian Game)
    if (white_elo != None) :
        white_elo = int(white_elo) #elos are stored as text in the PGN (ex. "719" -> 719)
    if (black_elo != None) :
        black_elo = int(black_elo)
    time_length = None
    if (start_time != None and end_time != None) : #can only calculate the length if we know when the game started and ended
        start_date = get_header(headers, "UTCDate") #chess.com also has the dates the game started and ended, which matters for daily games that last several days
        end_date = get_header(headers, "EndDate")
        time_length = calculate_time_length(start_time, end_time, start_date, end_date)
    return date, white_player, black_player, white_elo, black_elo, time_control, termination, start_time, end_time, link, time_length, eco, opening

def calculate_time_length(start_time: str, end_time: str, start_date: str = None, end_date: str = None) :
    """
    Function that takes in the start time and end time of a game and calculates the length of the game in seconds.  If the start and end dates are given too,
    those are used as well, which is needed for daily games that can last several days

    Parameters
    ----------
    start_time : str
        the UTC start time of the game (ex. 8:34:58)
    end_time : str
        the UTC end time of the game (ex. 8:36:15)
    start_date : str
        the UTC date the game started (ex. 2024.12.20) (optional)
    end_date : str
        the UTC date the game ended (ex. 2024.12.23) (optional)

    Returns
    -------
    time_length : int
        the length of the game in seconds
    """
    if (start_date != None and end_date != None) :
        start = datetime.datetime.strptime(start_date + " " + start_time, "%Y.%m.%d %H:%M:%S")
        end = datetime.datetime.strptime(end_date + " " + end_time, "%Y.%m.%d %H:%M:%S")
        return int((end - start).total_seconds())
    start_time = start_time.split(":")
    end_time = end_time.split(":")
    start_time = [int(x) for x in start_time]
    end_time = [int(x) for x in end_time]
    time_length = (end_time[0]-start_time[0])*3600 + (end_time[1]-start_time[1])*60 + (end_time[2]-start_time[2])
    if (time_length < 0) : #without dates, the best we can do is assume the game went past midnight (ex. started at 23:59:00 and ended at 0:02:00), so we add a day's worth of seconds
        time_length += 86400
    return time_length

def extract_winner(result: str, white_player: str, black_player: str) :
    """
    Function that takes in the result of the game (ex. "1-0") and the two players, and returns the winner (ex. aronfrish), or "draw" if the game was drawn.
    Returns None if the game doesn't have a result yet (ex. a game that's still going)

    Parameters
    ----------
    result : str
        the result of the game, from the PGN ("1-0" means white won, "0-1" means black won, and "1/2-1/2" means it was a draw)
    white_player : str
        the white player of the game
    black_player : str
        the black player of the game

    Returns
    -------
    str
        the winner of the game (ex. aronfrish or draw)
    """
    if (result == "1-0") :
        return white_player
    if (result == "0-1") :
        return black_player
    if (result == "1/2-1/2") :
        return "draw"
    return None

def same_pieces(board: chess.BaseBoard, other: chess.BaseBoard) :
    """
    Function that returns whether two boards have all of the same pieces on the same squares (whose turn it is, castling, etc... don't matter).  This is what comparing the piece part of two FENs does,
    but a lot faster, since the chess library already stores where each type of piece is as a number, so the numbers can just be compared
    """
    return (board.occupied_co[chess.WHITE] == other.occupied_co[chess.WHITE] and board.occupied_co[chess.BLACK] == other.occupied_co[chess.BLACK] and board.pawns == other.pawns and board.knights == other.knights
            and board.bishops == other.bishops and board.rooks == other.rooks and board.queens == other.queens and board.kings == other.kings)

def start_engine(engine_path: str = None, download: bool = None) :
    """
    Function that finds the stockfish engine (using find_engine()) and starts it up, so it can evaluate positions.  Remember to call quit() on the engine when you're done with it

    Parameters
    ----------
    engine_path : str
        the location of the stockfish engine (optional)
    download : bool
        what to do if stockfish isn't found (refer to find_engine() for more info)

    Returns
    -------
    chess.engine.SimpleEngine
        the stockfish engine, ready to evaluate positions
    """
    engine_path = find_engine(engine_path, download)
    try :
        return chess.engine.SimpleEngine.popen_uci(engine_path)
    except OSError : #the file exists, but it isn't a program that can be run (ex. a text file)
        raise FileNotFoundError("Couldn't start stockfish at " + engine_path + ".  Make sure it's the stockfish program itself (ex. stockfish.exe)")

def evaluate_position(engine: chess.engine.SimpleEngine, board: chess.Board, depth: int) :
    """
    Function that uses stockfish to evaluate a position, and returns who it favors (white or black) and by how much.  The score is shown the same way chess.com shows it,
    from white's point of view: positive is good for white and negative is good for black (ex. "+1.50" means white is up about a pawn and a half, "-0.80" means black
    is better).  If there's a forced checkmate, the score shows how many moves away it is (ex. "#3" means white has mate in 3, "#-3" means black has mate in 3).
    If the game is already over, the score is the result of the game (ex. "1-0", "0-1" or "1/2-1/2")

    Parameters
    ----------
    engine : chess.engine.SimpleEngine
        the stockfish engine
    board : chess.Board
        the position to evaluate
    depth : int
        how many moves ahead stockfish looks (higher is more accurate, but slower)

    Returns
    -------
    dict
        the evaluation of the position, with the score (ex. "+1.50"), the score as a number of pawns (ex. 1.5), who it favors ("white", "black" or "equal"), and the best move (ex. "e2e4")
        ex. {"score": "+1.50", "pawns": 1.5, "favors": "white", "best_move": "e2e4"}
        pawns is handy for graphing or comparing positions.  For a forced mate it's 100 (white mating) or -100 (black mating), so mates show up off the charts
    """
    if (board.is_checkmate()) : #the game is over, so there's nothing for stockfish to look at
        if (board.turn == chess.WHITE) : #white is the one who got checkmated
            return {"score": "0-1", "pawns": -100, "favors": "black", "best_move": None}
        return {"score": "1-0", "pawns": 100, "favors": "white", "best_move": None}
    if (board.is_game_over()) : #stalemate, insufficient material, etc...
        return {"score": "1/2-1/2", "pawns": 0, "favors": "equal", "best_move": None}
    info = engine.analyse(board, chess.engine.Limit(depth=depth))
    score = info["score"].white() #the score from white's point of view, the same way chess.com shows it
    if (score.is_mate()) :
        mate = score.mate() #how many moves until mate (positive if white is mating, negative if black is mating)
        evaluation = "#" + str(mate)
        if (mate > 0) :
            favors = "white"
            pawns = 100
        else :
            favors = "black"
            pawns = -100
    else :
        pawns = round(score.score() / 100, 2) #stockfish scores in centipawns (hundredths of a pawn), so 150 -> 1.5 pawns
        evaluation = "{:+.2f}".format(pawns) #ex. 1.5 -> "+1.50" and -0.8 -> "-0.80"
        if (pawns >= 0.5) : #a lead of less than half a pawn is basically even
            favors = "white"
        elif (pawns <= -0.5) :
            favors = "black"
        else :
            favors = "equal"
    best_move = None
    if ("pv" in info and len(info["pv"]) > 0) : #pv is the line of moves stockfish thinks is best, so the first one is the best move
        best_move = info["pv"][0].uci()
    return {"score": evaluation, "pawns": pawns, "favors": favors, "best_move": best_move}

class Board :
    """
    Board class that represents a chess game (from chess.com, lichess, or any other PGN).  Each object contains data, such start time, end time, the white player, the elo of the black player, and so on.
    The board also has several methods to help with the analysis of boards.  This includes the move method, which simulates a move
    of the board, as well as the reset method, which resets the board to its original state.  The FEN (Forsyth–Edwards Notation) and next move can be retrieved at any time as well.
    The board can also be evaluated with stockfish at any point in the game to see whether the position favors white or black (if stockfish isn't installed, it offers to download it).

    Parameters
    ----------
    pgn : str
        the PGN of the game (in the format provided by the Chess.com API) of the game, which includes info about the game
    time_class : str
        the type of game (ex. "bullet", "blitz", "rapid" or "daily").  The chess.com and lichess APIs provide this separately from the PGN, so it's passed in (optional)

    Attributes
    ----------
    pgn : str
        the PGN of the game (in the format provided by the Chess.com API) of the game, which includes info about the game
    date : str
        the date of the game
    white_player : str
        the white player of the game
    black_player : str
        the black player of the game
    white_elo : int
        the elo of the white player
    black_elo : int
        the elo of the black player
    time_control : str
        the time restriction of the game (ex. 10 minute rapid game or 600 seconds)
    time_class : str
        the type of game (ex. "bullet", "blitz", "rapid" or "daily" on chess.com, or "classical" and "correspondence" on lichess)
    termination : str
        how the game ended (ex. aronfrish won by resignation)
    start_time : str
        the UTC start time of the game (ex. 8:34:58)
    end_time : str
        the UTC end time of the game (ex. 8:36:15)
    link : str
        the link to the game (on chess.com or lichess)
    time_length : int
        the length of the game in seconds
    eco : str
        the ECO code of the opening (ex. C50)
    opening : str
        the name of the opening, according to chess.com or lichess (ex. Italian Game)
    __pgn : io.StringIO
        the PGN of the game, converted to be usable by chess.pgn
    game : chess.pgn.Game
        the game object, created by chess.pgn.read_game
    board : chess.Board
        the board object, using the chess.pgn library
    moves_left : list
        a list of the moves left in the game (length will be reduced as move method is called, but can be reset with reset method)
    final_state : str
        a visual representation of the final state of the board, after all moves have been made
    winner : str
        the winner of the game (ex. aronfrish or draw)

    Methods
    -------
    move()
        Simulates a move on the board.  This will pop the first element in moves_left, and push it to the board.  If there are no moves left, an exception will be raised.
    get_board()
        Returns the board object
    get_fen()
        Returns the FEN of the board, in its current state
    has_move()
        Returns whether there are moves left in the game
    reset()
        Resets the board to the beginning of the game
    contains_fen(fen: str)
        Simulates the board through all moves, checking after each move is made to see if the current FEN of the board matches the given FEN.  If it does, the method returns True.  Otherwise, it returns False.  This method is used to check if the state of the game ever matches a given FEN.
    get_next_move()
        Returns the next move in the game
    get_final_state()
        Returns a visual representation of the final state of the board, after all moves have been made
    evaluate(depth: int, engine_path: str)
        Uses stockfish to evaluate the board in its current state, and returns who the position favors (white or black) and by how much
    evaluate_game(depth: int, engine_path: str)
        Uses stockfish to evaluate the position after every move in the game, which shows how the advantage changed over the course of the game
    analyze(depth: int, engine_path: str) and analysis(depth: int, engine_path: str)
        Other names for evaluate()
    analyze_game(depth: int, engine_path: str)
        Other name for evaluate_game()
    """

    def __init__(self, pgn: str, time_class: str = None) :
        """
        Constructor for the Board class.  Takes in the PGN of the game (in the format provided by the Chess.com API) and sets the attributes of the board object,
        including the board object, PGN, date, white player, black elo, time control, etc... (all of which can be retrieved)
        """
        self.pgn = pgn #storing original PGN
        self.__pgn = io.StringIO(pgn) #converting to be usable by chess.pgn
        self.game = chess.pgn.read_game(self.__pgn) #creating game object
        if (self.game == None) : #read_game() returns None when there's no game in the PGN (ex. an empty string)
            raise ValueError("Couldn't read a chess game from the given PGN")
        self.date, self.white_player, self.black_player, self.white_elo, self.black_elo, self.time_control, self.termination, self.start_time, self.end_time, self.link, self.time_length, self.eco, self.opening = retrieve_info(self.game)
        self.time_class = time_class #type of game (ex. rapid or bullet)
        self.board = self.game.board() #creating board object
        self.moves_left = list(self.game.mainline_moves()) #moves left in the game (length will be reduced as move method is called, but can be reset with reset method)
        self.final_state = self.get_final_state() #visual representation of the final state of the board, after all moves have been made
        self.winner = extract_winner(self.game.headers.get("Result"), self.white_player, self.black_player) #winner of the game (ex. aronfrish or draw)

    def __str__(self) :
        """
        Returns the string representation of the board, which is a visual representation of the board in its current state
        """
        return str(self.board)

    def __repr__(self) :
        """
        Returns a short description of the game (ex. "Board(aronfrish vs hikaru, 2023.05.11)"), which is what shows up when you print a list of games
        """
        return "Board(" + str(self.white_player) + " vs " + str(self.black_player) + ", " + str(self.date) + ")"

    def move(self) :
        """
        Simulates a move on the board.  This will pop the first element in moves_left, and push it to the board.  If there are no moves left, an exception will be raised.
        """
        if (len(self.moves_left)<=0) :
            raise Exception("Move method called but no moves left in the game")
        move = self.moves_left.pop(0)
        self.board.push(move)

    def get_board(self) :
        """
        Returns the board object
        """
        return self.board

    def get_fen(self) :
        """
        Returns the FEN (Forsyth–Edwards Notation) of the board, in its current state.  This is just the part of the FEN that shows where the pieces are (ex. rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR), without whose turn it is, castling, etc...
        """
        return self.board.board_fen() #board_fen() only builds the piece part of the FEN, which is a lot faster than building the whole FEN and cutting it

    def has_move(self) :
        """
        Returns whether there are moves left in the game
        """
        return (len(self.moves_left)>0)

    def reset(self) :
        """
        Resets the board to the beginning of the game.  This will reset the board to a new state, and reset moves_left to be full of all of the moves of the game again.
        """
        self.board = self.game.board() #creating a new board object, at the start of the game
        self.moves_left = list(self.game.mainline_moves()) #refilling moves_left with all of the moves of the game

    def contains_fen(self, fen: str) :
        """
        Simulates the board through all moves, checking after each move is made to see if the current FEN of the board matches the given FEN.  If it does, the method returns True.  Otherwise, it returns False.  This method is used to check if the state of the game ever matches a given FEN.

        Parameters
        ----------
        fen : str
            the given FEN to check if the board ever matches.  This can be the whole FEN (ex. copied from chess.com) or just the part that shows where the pieces are

        Returns
        -------
        bool
            True if the board ever matches the given FEN, False otherwise
        """
        fen = fen.strip().split(" ")[0] #if a whole FEN is given (ex. copied from chess.com), we only need the part that shows where the pieces are
        try :
            target = chess.BaseBoard(fen) #turning the FEN into a board once, since comparing two boards is much faster than building the FEN after every move
        except ValueError : #the FEN isn't a real position (ex. an empty string), so the board can never match it
            return False
        self.reset()
        if same_pieces(self.board, target) : #checking the starting position too, before any moves are made
            return True
        while(self.has_move()) :
            self.move()
            if same_pieces(self.board, target) :
                return True
        return False

    #old names for get_fen() and contains_fen(), so code written for older versions of chess-analytica still works
    get_FEN = get_fen
    contains_FEN = contains_fen

    @property
    def PGN(self) :
        """
        Old name for the pgn attribute, so code written for older versions of chess-analytica still works
        """
        return self.pgn

    def get_next_move(self) :
        """
        Returns the next move in the game, or None if there are no moves left
        """
        if (not self.has_move()) :
            return None
        return self.moves_left[0]

    def get_final_state(self) :
        """
        Returns a visual representation of the final state of the board, after all moves have been made
        """
        temp_board = self.board.copy() #creating temp board. This is necessary because if you simulate all the moves and then reset the board, it will cause an infinite loop, as it will calculate the final state, reinitialize itself, and then calculate the final state again, and so on.
        for move in self.moves_left : #for each move in current board object
            temp_board.push(move) #push the move to the temp board
        final_state = str(temp_board) #get the string representation of the temp board
        return final_state

    def evaluate(self, depth: int = 15, engine_path: str = None, download: bool = None) :
        """
        Uses stockfish to evaluate the board in its current state, and returns who the position favors (white or black) and by how much.  Since it uses the current
        state of the board, you can call move() a few times first to evaluate the position at any point in the game.  This requires stockfish, and if it isn't installed, it offers to download it

        Parameters
        ----------
        depth : int
            how many moves ahead stockfish looks (higher is more accurate, but slower).  Default is 15
        engine_path : str
            the location of the stockfish engine.  Only needed if stockfish isn't on the system PATH and wasn't downloaded by chess-analytica (optional)
        download : bool
            what to do if stockfish isn't found.  True downloads it without asking, False raises an error, and None (the default) asks in the command line (refer to find_engine() for more info)

        Returns
        -------
        dict
            the evaluation of the position, with the score (ex. "+1.50"), who it favors ("white", "black" or "equal"), and the best move (ex. "e2e4")
            ex. {"score": "+1.50", "pawns": 1.5, "favors": "white", "best_move": "e2e4"}
            The score is from white's point of view, like on chess.com (refer to the evaluate_position() function for more info)
        """
        if (self.board.is_game_over()) : #the game is already over (ex. checkmate), so there's no need for stockfish
            return evaluate_position(None, self.board, depth)
        engine = start_engine(engine_path, download) #starting up stockfish
        try :
            evaluation = evaluate_position(engine, self.board, depth)
        finally :
            engine.quit() #always shutting down stockfish when we're done, even if something went wrong, so it isn't left running in the background
        return evaluation

    def evaluate_game(self, depth: int = 12, engine_path: str = None, download: bool = None) :
        """
        Uses stockfish to evaluate the position after every move in the game, which shows how the advantage changed over the course of the game (like the graph in chess.com's game review).
        This uses a temp board, so the actual board isn't moved.  This requires stockfish, and if it isn't installed, it offers to download it

        Parameters
        ----------
        depth : int
            how many moves ahead stockfish looks for each position (higher is more accurate, but slower).  Default is 12, which is a bit lower than evaluate() since every move is being evaluated
        engine_path : str
            the location of the stockfish engine.  Only needed if stockfish isn't on the system PATH and wasn't downloaded by chess-analytica (optional)
        download : bool
            what to do if stockfish isn't found (refer to evaluate() for more info)

        Returns
        -------
        list
            a list of evaluations, one for each move in the game.  Each one is the same as what evaluate() returns, plus the move that was played (ex. "e2e4")
            ex. [{"score": "+0.30", "pawns": 0.3, "favors": "equal", "best_move": "e7e5", "move": "e2e4"}, ...]
        """
        temp_board = self.game.board() #creating temp board, so the actual board isn't moved
        evaluations = []
        engine = start_engine(engine_path, download) #starting up stockfish (only once, since starting it up for every move would be slow)
        try :
            for move in self.game.mainline_moves() :
                temp_board.push(move)
                evaluation = evaluate_position(engine, temp_board, depth)
                evaluation["move"] = move.uci() #the move that was just played (ex. e2e4)
                evaluations.append(evaluation)
        finally :
            engine.quit() #always shutting down stockfish when we're done, even if something went wrong, so it isn't left running in the background
        return evaluations

    #other names for evaluate() and evaluate_game(), since "analyze" is what a lot of people will try first
    analyze = evaluate
    analysis = evaluate
    analyze_game = evaluate_game
