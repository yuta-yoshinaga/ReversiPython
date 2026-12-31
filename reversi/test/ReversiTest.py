################################################################################
#	@file			ReversiTest.py
#	@brief			リバーシテストクラス実装ファイル
#	@author			Yuta Yoshinaga
#	@date			2018.11.12
#	$Version:		$
#	$Revision:		$
#
# (c) 2018 Yuta Yoshinaga.
#
# Released under the MIT License. See the LICENSE file for details.
#
################################################################################

from model import Reversi
from model import ReversiConst

################################################################################
#	@class		ReversiTest
#	@brief		リバーシテストクラス
#
################################################################################


class ReversiTest:

    ############################################################################
    #	@brief			コンストラクタ
    #	@fn				__init__(self)
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.12
    #
    ############################################################################
    def __init__(self):
        self.tgt = Reversi.Reversi(8, 8)

    def test_case1(self):
        self.tgt.mMasuSts = [[0 for i in range(8)] for j in range(8)]
        if self.tgt.mMasuSts != None:
            print("TEST CASE1 OK")
        else:
            print("TEST CASE1 NG " + str(self.tgt.mMasuSts))

    def test_case2(self):
        self.tgt.mMasuStsOld = [[0 for i in range(8)] for j in range(8)]
        if self.tgt.mMasuStsOld != None:
            print("TEST CASE2 OK")
        else:
            print("TEST CASE2 NG " + str(self.tgt.mMasuStsOld))

    def test_case3(self):
        self.tgt.mMasuStsEnaB = [[0 for i in range(8)] for j in range(8)]
        if self.tgt.mMasuStsEnaB != None:
            print("TEST CASE3 OK")
        else:
            print("TEST CASE3 NG " + str(self.tgt.mMasuStsEnaB))

    def test_case4(self):
        self.tgt.mMasuStsCntB = [[0 for i in range(8)] for j in range(8)]
        if self.tgt.mMasuStsCntB != None:
            print("TEST CASE4 OK")
        else:
            print("TEST CASE4 NG " + str(self.tgt.mMasuStsCntB))

    def test_case7(self):
        self.tgt.mMasuPointB = [0 for i in range(8 * 8)]
        if self.tgt.mMasuPointB != None:
            print("TEST CASE7 OK")
        else:
            print("TEST CASE7 NG " + str(self.tgt.mMasuPointB))

    def test_case8(self):
        self.tgt.mMasuPointCntB = 1
        if self.tgt.mMasuPointCntB == 1:
            print("TEST CASE8 OK")
        else:
            print("TEST CASE8 NG " + str(self.tgt.mMasuPointCntB))

    def test_case9(self):
        self.tgt.mMasuBetCntB = 1
        if self.tgt.mMasuBetCntB == 1:
            print("TEST CASE9 OK")
        else:
            print("TEST CASE9 NG " + str(self.tgt.mMasuBetCntB))

    def test_case10(self):
        self.tgt.mMasuStsEnaW = [[0 for i in range(8)] for j in range(8)]
        if self.tgt.mMasuStsEnaW != None:
            print("TEST CASE10 OK")
        else:
            print("TEST CASE10 NG " + str(self.tgt.mMasuStsEnaW))

    def test_case11(self):
        self.tgt.mMasuStsCntW = [[0 for i in range(8)] for j in range(8)]
        if self.tgt.mMasuStsCntW != None:
            print("TEST CASE11 OK")
        else:
            print("TEST CASE11 NG " + str(self.tgt.mMasuStsCntW))

    def test_case14(self):
        self.tgt.mMasuPointW = [0 for i in range(8 * 8)]
        if self.tgt.mMasuPointW != None:
            print("TEST CASE14 OK")
        else:
            print("TEST CASE14 NG " + str(self.tgt.mMasuPointW))

    def test_case15(self):
        self.tgt.mMasuPointCntW = 1
        if self.tgt.mMasuPointCntW == 1:
            print("TEST CASE15 OK")
        else:
            print("TEST CASE15 NG " + str(self.tgt.mMasuPointCntW))

    def test_case16(self):
        self.tgt.mMasuBetCntW = 1
        if self.tgt.mMasuBetCntW == 1:
            print("TEST CASE16 OK")
        else:
            print("TEST CASE16 NG " + str(self.tgt.mMasuBetCntW))

    def test_case17(self):
        self.tgt.mMasuCnt = 1
        if self.tgt.mMasuCnt == 1:
            print("TEST CASE17 OK")
        else:
            print("TEST CASE17 NG " + str(self.tgt.mMasuCnt))

    def test_case18(self):
        self.tgt.mMasuCntMax = 1
        if self.tgt.mMasuCntMax == 1:
            print("TEST CASE18 OK")
        else:
            print("TEST CASE18 NG " + str(self.tgt.mMasuCntMax))

    def test_case19(self):
        self.tgt.mMasuHist = [0 for i in range(8 * 8)]
        if self.tgt.mMasuHist != None:
            print("TEST CASE19 OK")
        else:
            print("TEST CASE19 NG " + str(self.tgt.mMasuHist))

    def test_case20(self):
        self.tgt.mMasuHistCur = 1
        if self.tgt.mMasuHistCur == 1:
            print("TEST CASE20 OK")
        else:
            print("TEST CASE20 NG " + str(self.tgt.mMasuHistCur))

    def test_case21(self):
        self.tgt = Reversi.Reversi(8, 8)
        self.tgt.reset()
        if self.tgt.mMasuBetCntB == 2 and self.tgt.mMasuBetCntW == 2:
            print("TEST CASE21 OK")
        else:
            print("TEST CASE21 NG " + str(self.tgt.mMasuBetCntB))

    def test_case22(self):
        self.tgt = Reversi.Reversi(8, 8)
        for y in range(8):
            for x in range(8):
                self.tgt.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_NONE, y, x)
        self.tgt.setmMasuBetCntB(7)
        self.tgt.setmMasuBetCntW(7)
        self.tgt.makeMasuSts(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
        self.tgt.makeMasuSts(ReversiConst.ReversiConst.REVERSI_STS_WHITE)
        actual = (self.tgt.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK), self.tgt.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE), self.tgt.getPointCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK), self.tgt.getPointCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE))
        if actual == (0, 0, 0, 0): print("TEST CASE22 OK")
        else: print("TEST CASE22 NG " + str(actual))

    def test_case23(self):
        self.tgt = Reversi.Reversi(8, 8)
        for y in range(8):
            for x in range(8):
                self.tgt.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_NONE, y, x)
        self.tgt.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_WHITE, 3, 2)
        self.tgt.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_BLACK, 3, 3)
        self.tgt.revMasuSts(ReversiConst.ReversiConst.REVERSI_STS_BLACK, 0, 0)
        self.tgt.revMasuSts(ReversiConst.ReversiConst.REVERSI_STS_BLACK, 3, 1)
        actual = (self.tgt.getMasuSts(3, 2), self.tgt.getMasuSts(3, 3))
        expected = (ReversiConst.ReversiConst.REVERSI_STS_BLACK, ReversiConst.ReversiConst.REVERSI_STS_BLACK)
        if actual == expected: print("TEST CASE23 OK")
        else: print("TEST CASE23 NG " + str(actual))

    def test_case24(self):
        ret = self.tgt.checkPara(0, 0, 1)
        if ret == 0:
            print("TEST CASE24 OK")
        else:
            print("TEST CASE24 NG " + str(ret))

    def test_case45(self):
        size = 8
        board = [[0 for _ in range(size)] for _ in range(size)]
        board[0][0] = ReversiConst.ReversiConst.REVERSI_STS_WHITE
        board[0][1] = ReversiConst.ReversiConst.REVERSI_STS_BLACK
        neighbors = [(0, 1), (1, 0), (1, 1), (0, 6), (1, 7), (1, 6),
                     (6, 0), (7, 1), (6, 1), (6, 7), (7, 6), (6, 6)]
        transforms = (
            lambda y, x: (y, x),
            lambda y, x: (y, size - 1 - x),
            lambda y, x: (size - 1 - y, x),
            lambda y, x: (x, y),
        )
        results = []
        for y, x in neighbors:
            values = []
            for transform in transforms:
                mirrored = [[0 for _ in range(size)] for _ in range(size)]
                for by in range(size):
                    for bx in range(size):
                        my, mx = transform(by, bx)
                        mirrored[my][mx] = board[by][bx]
                my, mx = transform(y, x)
                game = Reversi.Reversi(size, size)
                for by in range(size):
                    for bx in range(size):
                        game.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_NONE, by, bx)
                for by in range(size):
                    for bx in range(size):
                        if mirrored[by][bx] != ReversiConst.ReversiConst.REVERSI_STS_NONE:
                            game.setMasuStsForcibly(mirrored[by][bx], by, bx)
                values.append(game.checkEdge(ReversiConst.ReversiConst.REVERSI_STS_BLACK, my, mx))
            results.append(values)
        safe = True
        for board_size in (6, 8):
            game = Reversi.Reversi(board_size, 20)
            for y, x in ((0, 1), (1, 0), (1, 1), (0, board_size - 2),
                         (1, board_size - 1), (1, board_size - 2),
                         (board_size - 2, 0), (board_size - 1, 1),
                         (board_size - 2, 1), (board_size - 2, board_size - 1),
                         (board_size - 1, board_size - 2),
                         (board_size - 2, board_size - 2)):
                safe = safe and game.checkEdge(ReversiConst.ReversiConst.REVERSI_STS_BLACK, y, x) in (0, 1)
        if safe and all(len(set(values)) == 1 for values in results):
            print("TEST CASE45 OK")
        else:
            print("TEST CASE45 NG " + str(results))

    def test_case28(self):
        ret = self.tgt.getMasuSts(3, 3)
        if ret == ReversiConst.ReversiConst.REVERSI_STS_BLACK:
            print("TEST CASE28 OK")
        else:
            print("TEST CASE28 NG " + str(ret))

    def test_case29(self):
        ret = self.tgt.getMasuStsOld(3, 3)
        if ret == ReversiConst.ReversiConst.REVERSI_STS_NONE:
            print("TEST CASE29 OK")
        else:
            print("TEST CASE29 NG " + str(ret))

    def test_case30(self):
        ret = self.tgt.getMasuStsEna(
            ReversiConst.ReversiConst.REVERSI_STS_BLACK, 2, 4)
        if ret != 0:
            print("TEST CASE30 OK")
        else:
            print("TEST CASE30 NG " + str(ret))

    def test_case31(self):
        ret = self.tgt.setMasuStsForcibly(
            ReversiConst.ReversiConst.REVERSI_STS_BLACK, 2, 4)
        if ret == 0:
            print("TEST CASE31 OK")
        else:
            print("TEST CASE31 NG " + str(ret))

    def test_case32(self):
        ret = self.tgt.setMasuCnt(6)
        if ret == 0:
            print("TEST CASE32 OK")
        else:
            print("TEST CASE32 NG " + str(ret))
        ret = self.tgt.setMasuCnt(8)

    def test_case33(self):
        ret = self.tgt.getPoint(ReversiConst.ReversiConst.REVERSI_STS_BLACK, 0)
        if ret != None:
            print("TEST CASE33 OK")
        else:
            print("TEST CASE33 NG " + str(ret))

    def test_case34(self):
        ret = self.tgt.getPointCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
        if ret == 4:
            print("TEST CASE34 OK")
        else:
            print("TEST CASE34 NG " + str(ret))

    def test_case35(self):
        ret = self.tgt.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
        if ret == 2:
            print("TEST CASE35 OK")
        else:
            print("TEST CASE35 NG " + str(ret))

    def test_case37(self):
        ret = self.tgt.getHistory(0)
        if ret != None:
            print("TEST CASE37 OK")
        else:
            print("TEST CASE37 NG " + str(ret))

    def test_case38(self):
        ret = self.tgt.getHistoryCnt()
        if ret == 0:
            print("TEST CASE38 OK")
        else:
            print("TEST CASE38 NG " + str(ret))

    def test_case40(self):
        ret = self.tgt.checkEdge(ReversiConst.ReversiConst.REVERSI_STS_BLACK,2,4)
        if ret == 0:
            print("TEST CASE40 OK")
        else:
            print("TEST CASE40 NG " + str(ret))

    def test_case41(self):
        ret = self.tgt.getEdgeSideZero(0,0)
        if ret == 0:
            print("TEST CASE41 OK")
        else:
            print("TEST CASE41 NG " + str(ret))

    def test_case42(self):
        ret = self.tgt.getEdgeSideOne(0,1)
        if ret == 0:
            print("TEST CASE42 OK")
        else:
            print("TEST CASE42 NG " + str(ret))

    def test_case43(self):
        ret = self.tgt.getEdgeSideTwo(0,2)
        if ret == 0:
            print("TEST CASE43 OK")
        else:
            print("TEST CASE43 NG " + str(ret))

    def test_case44(self):
        ret = self.tgt.getEdgeSideThree(0,3)
        if ret == 0:
            print("TEST CASE44 OK")
        else:
            print("TEST CASE44 NG " + str(ret))

    def test_case46(self):
        tgt = Reversi.Reversi(20, 20)
        colors = (ReversiConst.ReversiConst.REVERSI_STS_BLACK, ReversiConst.ReversiConst.REVERSI_STS_WHITE)
        results = []
        for y, x in ((20, 0), (0, 20), (20, 20), (-1, 0), (0, -1)):
            calls = (lambda: tgt.getMasuSts(y, x), lambda: tgt.getMasuStsOld(y, x),
                     lambda: tgt.getMasuStsEna(colors[0], y, x),
                     lambda: tgt.getMasuStsCnt(colors[0], y, x),
                     lambda: tgt.setMasuSts(colors[0], y, x),
                     lambda: tgt.setMasuSts(colors[1], y, x))
            expected = (-1, -1, 0, -1, -1, -1)
            actual = []
            for call in calls:
                try:
                    actual.append(call())
                except Exception as exc:
                    actual.append(str(exc))
            results.append(tuple(actual) == expected)
        if all(results): print("TEST CASE46 OK")
        else: print("TEST CASE46 NG " + str(results))

    def test_case47(self):
        tgt = Reversi.Reversi(20, 20)
        color = ReversiConst.ReversiConst.REVERSI_STS_WHITE
        ret = tgt.setMasuStsForcibly(color, 19, 19)
        actual = (ret, tgt.getMasuSts(19, 19), tgt.getMasuStsOld(19, 19), tgt.getMasuStsCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK, 19, 19))
        expected = (0, color, 0, 0)
        if actual == expected: print("TEST CASE47 OK")
        else: print("TEST CASE47 NG " + str(actual))

    def test_case48(self):
        tgt = Reversi.Reversi(20, 20)
        colors = (ReversiConst.ReversiConst.REVERSI_STS_BLACK, ReversiConst.ReversiConst.REVERSI_STS_WHITE)
        try:
            actual = (tgt.getPoint(colors[0], 399) is not None, tgt.getPoint(colors[1], 399) is not None, tgt.getHistory(399) is not None, tgt.getPoint(colors[0], 400), tgt.getPoint(colors[1], 400), tgt.getHistory(400), tgt.getPoint(colors[0], -1), tgt.getPoint(colors[1], -1), tgt.getHistory(-1))
        except Exception as exc:
            actual = str(exc)
        expected = (True, True, True, None, None, None, None, None, None)
        if actual == expected: print("TEST CASE48 OK")
        else: print("TEST CASE48 NG " + str(actual))

    def test_case49(self):
        tgt = Reversi.Reversi(10, 20)
        color = ReversiConst.ReversiConst.REVERSI_STS_BLACK
        ena = tgt.getMasuStsEna(color, 6, 4)
        tgt.setMasuCnt(6)
        try:
            actual = (ena != 0, tgt.setMasuSts(color, 6, 4), tgt.getHistoryCnt())
        except Exception as exc:
            actual = (ena != 0, str(exc), tgt.getHistoryCnt())
        expected = (True, -1, 0)
        if actual == expected: print("TEST CASE49 OK")
        else: print("TEST CASE49 NG " + str(actual))

    def test_case50(self):
        tgt = Reversi.Reversi(8, 20)
        actual = (tgt.setMasuCnt(20), tgt.setMasuCnt(21), tgt.mMasuCnt)
        expected = (0, -1, 20)
        if actual == expected: print("TEST CASE50 OK")
        else: print("TEST CASE50 NG " + str(actual))

obj = ReversiTest()
obj.test_case1()
obj.test_case2()
obj.test_case3()
obj.test_case4()
obj.test_case7()
obj.test_case8()
obj.test_case9()
obj.test_case10()
obj.test_case11()
obj.test_case14()
obj.test_case15()
obj.test_case16()
obj.test_case17()
obj.test_case18()
obj.test_case19()
obj.test_case20()
obj.test_case21()
obj.test_case22()
obj.test_case23()
obj.test_case24()
obj.test_case28()
obj.test_case29()
obj.test_case30()
obj.test_case31()
obj.test_case32()
obj.test_case33()
obj.test_case34()
obj.test_case35()
obj.test_case37()
obj.test_case38()
obj.test_case40()
obj.test_case41()
obj.test_case42()
obj.test_case43()
obj.test_case44()
obj.test_case45()
obj.test_case46()
obj.test_case47()
obj.test_case48()
obj.test_case49()
obj.test_case50()
