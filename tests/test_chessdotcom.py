import unittest
import os
from chess_analytica import Board, Profile, ChessDotCom
from chess_analytica.chessdotcom import GAME_TYPES

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR" #the starting position, which every game has
FOUR_KNIGHTS = "r1bqkb1r/pppp1ppp/2n2n2/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R"


class ProfileTesting(unittest.TestCase):
    """
    Tests using a real chess.com account.  The account can keep playing, so these tests never check exact numbers (ex. "21 games").
    Instead they check things that are true for any account (ex. every game is either a white game or a black game)
    """

    @classmethod
    def setUpClass(cls):
        cls.profile = Profile("aronfrishb", False) #a small account, so the tests run quickly.  Only scraped once for all the tests, so we're not hitting the API over and over
        cls.total = len(cls.profile.games)

    def setUp(self) :
        self.profile.filter_game_type("all") #every test starts with no filter

    def test_user_info(self) :
        self.assertEqual(self.profile.username, "aronfrishb")
        self.assertTrue(self.total > 0)
        for type in GAME_TYPES : #every type has stats, even ones the player never played (those are all 0s instead of crashing)
            stats = self.profile.stats[type]
            self.assertEqual(stats["played"], stats["won"] + stats["lost"] + stats["drawn"])

    def test_filter_game_type(self) :
        count = 0
        for type in GAME_TYPES :
            self.profile.filter_game_type(type)
            for game in self.profile.games :
                self.assertEqual(game.time_class, type)
            count += len(self.profile.games)
        self.assertEqual(count, self.total) #every game is exactly one type
        self.profile.filter_game_type("600") #filtering by time control instead of type
        for game in self.profile.games :
            self.assertEqual(game.time_control, "600")
        self.profile.filter_game_type("all") #resetting filter
        self.assertEqual(len(self.profile.games), self.total)

    def test_white_and_black_games(self) :
        self.assertEqual(len(self.profile.white_games) + len(self.profile.black_games), self.total)
        for game in self.profile.white_games :
            self.assertEqual(game.white_player.lower(), "aronfrishb")
        for game in self.profile.black_games :
            self.assertEqual(game.black_player.lower(), "aronfrishb")

    def test_find_games_with_fen(self) :
        self.assertEqual(len(self.profile.find_games_with_fen(START)), self.total) #every game starts from the starting position
        for game in self.profile.find_games_with_fen(FOUR_KNIGHTS) :
            self.assertTrue(game.contains_fen(FOUR_KNIGHTS))
        self.assertEqual(self.profile.find_games_with_fen("8/8/8/8/8/8/8/8"), []) #a FEN that never happens

    def test_find_games_with_fen_and_color(self) :
        white = self.profile.find_games_with_fen_and_color(FOUR_KNIGHTS, True)
        black = self.profile.find_games_with_fen_and_color(FOUR_KNIGHTS, False)
        self.assertEqual(len(white) + len(black), len(self.profile.find_games_with_fen(FOUR_KNIGHTS)))
        self.assertEqual(len(self.profile.find_games_with_fen_and_color(START, True)), len(self.profile.white_games))

    def test_find_moves_after_fen(self) :
        moves, frequencies = self.profile.find_moves_after_fen(START, True) #the player's first moves as white
        self.assertTrue(sum(frequencies) <= len(self.profile.white_games)) #at most one move per game (a game with no moves has none)
        self.assertEqual(frequencies, sorted(frequencies, reverse=True)) #most common first
        self.assertEqual(len(moves), len(set(moves))) #each move is only listed once

    def test_most_common_move(self) :
        moves, frequencies = self.profile.find_moves_after_fen(START, True)
        self.assertEqual(self.profile.most_common_move(START, True), moves[0])

    def test_move_table(self) :
        moves, frequencies = self.profile.find_moves_after_fen(START, True)
        self.assertEqual(self.profile.move_table(START, True).split("\n")[0], moves[0] + ": " + str(frequencies[0]))
        self.assertEqual(self.profile.move_table("8/8/8/8/8/8/8/8", True), "No games found with FEN: 8/8/8/8/8/8/8/8") #a FEN that never happens

    def test_find_games_with_opening(self) :
        self.assertEqual(len(self.profile.find_games_with_opening("king's pawn")), len(self.profile.find_games_with_opening("Kings Pawn"))) #the apostrophe and capitals shouldn't matter
        for game in self.profile.find_games_with_opening("Kings Pawn") :
            self.assertTrue("kings pawn" in game.opening.lower())
        self.assertEqual(len(self.profile.find_games_with_opening("Not A Real Opening")), 0)

    def test_usernames_are_not_case_sensitive(self) :
        profile = Profile("AronFrishB", False) #same account, typed with capitals
        self.assertEqual(len(profile.white_games), len(self.profile.white_games))
        self.assertEqual(len(profile.black_games), len(self.profile.black_games))

    def test_old_names_still_work(self) :
        #code written for older versions uses ChessDotCom.Profile and the capitalized FEN methods, so those should still work
        from chess_analytica.ChessDotCom import Profile as OldProfile
        self.assertIs(OldProfile, Profile)
        self.assertIs(ChessDotCom.Profile, Profile)
        self.assertEqual(len(self.profile.find_games_with_FEN(FOUR_KNIGHTS)), len(self.profile.find_games_with_fen(FOUR_KNIGHTS)))
        self.assertEqual(len(self.profile.find_games_with_FEN_and_Color(FOUR_KNIGHTS, True)), len(self.profile.find_games_with_fen_and_color(FOUR_KNIGHTS, True)))
        self.assertEqual(self.profile.find_moves_after_FEN(START, True), self.profile.find_moves_after_fen(START, True))


class CacheTesting(unittest.TestCase):

    def test_save_and_load(self) :
        if (os.path.exists("cache/aronfrishb.json")) :
            os.remove("cache/aronfrishb.json") #starting fresh, so the first profile has to scrape the API
        try :
            first = Profile("aronfrishb", True) #no cache file yet, so this scrapes the API and saves it
            self.assertTrue(os.path.exists("cache/aronfrishb.json"))
            second = Profile("aronfrishb", True) #this time it should load from the cache file
            self.assertEqual(first.info, second.info)
            self.assertEqual(first.stats, second.stats)
            self.assertEqual(len(first.games), len(second.games))
        finally :
            if (os.path.exists("cache/aronfrishb.json")) :
                os.remove("cache/aronfrishb.json") #deleting the cache file this test made
            if (os.path.exists("cache") and os.listdir("cache") == []) :
                os.rmdir("cache") #deleting the cache folder too, if this test was the one that made it


class HelperFunctionTesting(unittest.TestCase):

    def test_sort_moves_and_frequencies(self) :
        moves, frequencies = ChessDotCom.sort_moves_and_frequencies(["g1f3", "d2d4", "d1h5"], [158, 26, 27])
        self.assertEqual(moves, ["g1f3", "d1h5", "d2d4"])
        self.assertEqual(frequencies, [158, 27, 26])

if __name__ == '__main__':
    unittest.main()
