################################################################################
#	@file			ReversiPlayTest.py
#	@brief			リバーシプレイテストクラス実装ファイル
#	@author			Yuta Yoshinaga
#	@date			2018.11.13
#	$Version:		$
#	$Revision:		$
#
# (c) 2018 Yuta Yoshinaga.
#
# Released under the MIT License. See the LICENSE file for details.
#
################################################################################

from model import ReversiPlay
from model import Reversi
from model import ReversiConst
from model import ReversiSetting

################################################################################
#	@class		ReversiPlayTest
#	@brief		リバーシプレイテストクラス
#
################################################################################


class ReversiPlayTest:

    class Recorder:
        def __init__(self):
            self.calls = []

        def ViewMsgDlg(self, *args): self.calls.append(('ViewMsgDlg', args))
        def DrawSingle(self, *args): self.calls.append(('DrawSingle', args))
        def CurColMsg(self, *args): self.calls.append(('CurColMsg', args))
        def CurStsMsg(self, *args): self.calls.append(('CurStsMsg', args))
        def Wait(self, *args): self.calls.append(('Wait', args))
        def LastMove(self, *args): self.calls.append(('LastMove', args))
        def Moves(self, *args): self.calls.append(('Moves', args))
        def GameResult(self, *args): self.calls.append(('GameResult', args))

    def fresh(self):
        self.tgt = ReversiPlay.ReversiPlay()
        self.recorder = self.Recorder()
        self.tgt.setmDelegate(self.recorder)

    ############################################################################
    #	@brief			コンストラクタ
    #	@fn				__init__(self)
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.13
    #
    ############################################################################
    def __init__(self):
        self.tgt = ReversiPlay.ReversiPlay()
        self.tgt.mDelegate = self

    ############################################################################
    #	@brief			メッセージダイアログ
    #	@fn				ViewMsgDlg(self, title , msg)
    #	@param[in]		self
    #	@param[in]		title	タイトル
    #	@param[in]		msg		メッセージ
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.13
    #
    ############################################################################
    def ViewMsgDlg(self, title, msg):
        print('ViewMsgDlg : title = ' + str(title) + ' msg = ' + str(msg))

    ############################################################################
    #	@brief			1マス描画
    #	@fn				DrawSingle(self, y, x, sts, bk, text)
    #	@param[in]		self
    #	@param[in]		y		Y座標
    #	@param[in]		x		X座標
    #	@param[in]		sts		ステータス
    #	@param[in]		bk		背景
    #	@param[in]		text	テキスト
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.13
    #
    ############################################################################
    def DrawSingle(self, y, x, sts, bk, text):
        print('DrawSingle : y = ' + str(y) + ' x = ' + str(x) + ' sts = ' + str(sts) +
              ' bk = ' + str(bk) + ' text = ' + str(text))

    ############################################################################
    #	@brief			現在の色メッセージ
    #	@fn				CurColMsg(self, text)
    #	@param[in]		self
    #	@param[in]		text	テキスト
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.13
    #
    ############################################################################
    def CurColMsg(self, text):
        print('CurColMsg : text = ' + str(text))

    ############################################################################
    #	@brief			現在のステータスメッセージ
    #	@fn				CurStsMsg(self, text)
    #	@param[in]		self
    #	@param[in]		text	テキスト
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.13
    #
    ############################################################################
    def CurStsMsg(self, text):
        print('CurStsMsg : text = ' + str(text))

    ############################################################################
    #	@brief			ウェイト
    #	@fn				Wait(self, time)
    #	@param[in]		self
    #	@param[in]		time	ウェイト時間(msec)
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.13
    #
    ############################################################################
    def Wait(self, time):
        print('Wait : time = ' + str(time))

    def LastMove(self, y, x):
        print('LastMove : y = ' + str(y) + ' x = ' + str(x))

    def Moves(self, text, canUndo):
        print('Moves : text = ' + str(text) + ' canUndo = ' + str(canUndo))

    def GameResult(self, winner, player, level):
        print('GameResult : winner = ' + str(winner) + ' player = ' + str(player) + ' level = ' + str(level))

    def test_case1(self):
        self.tgt.mReversi = Reversi.Reversi(
            ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL, ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL)
        if self.tgt.mReversi != None:
            print("TEST CASE1 OK")
        else:
            print("TEST CASE1 NG " + str(self.tgt.mReversi))

    def test_case2(self):
        self.tgt.mSetting = ReversiSetting.ReversiSetting()
        if self.tgt.mSetting != None:
            print("TEST CASE2 OK")
        else:
            print("TEST CASE2 NG " + str(self.tgt.mSetting))

    def test_case3(self):
        self.tgt.mCurColor = 1
        if self.tgt.mCurColor == 1:
            print("TEST CASE3 OK")
        else:
            print("TEST CASE3 NG " + str(self.tgt.mCurColor))

    def test_case4(self):
        self.tgt.mCpu = [0 for i in range(
            ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL * ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL)]
        if self.tgt.mCpu != None:
            print("TEST CASE4 OK")
        else:
            print("TEST CASE4 NG " + str(self.tgt.mCpu))

    def test_case5(self):
        self.tgt.mEdge = [0 for i in range(
            ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL * ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL)]
        if self.tgt.mEdge != None:
            print("TEST CASE5 OK")
        else:
            print("TEST CASE5 NG " + str(self.tgt.mEdge))

    def test_case6(self):
        self.tgt.mPassEnaB = 1
        if self.tgt.mPassEnaB == 1:
            print("TEST CASE6 OK")
        else:
            print("TEST CASE6 NG " + str(self.tgt.mPassEnaB))

    def test_case7(self):
        self.tgt.mPassEnaW = 1
        if self.tgt.mPassEnaW == 1:
            print("TEST CASE7 OK")
        else:
            print("TEST CASE7 NG " + str(self.tgt.mPassEnaW))

    def test_case8(self):
        self.tgt.mGameEndSts = 1
        if self.tgt.mGameEndSts == 1:
            print("TEST CASE8 OK")
        else:
            print("TEST CASE8 NG " + str(self.tgt.mGameEndSts))

    def test_case9(self):
        self.tgt.mPlayLock = 1
        if self.tgt.mPlayLock == 1:
            print("TEST CASE9 OK")
        else:
            print("TEST CASE9 NG " + str(self.tgt.mPlayLock))

    def test_case10(self):
        self.tgt.mDelegate = self
        self.tgt.ViewMsgDlgLocal('テスト', 'メッセージ')
        self.tgt.DrawSingleLocal(0, 1, 2, 3, 'テキスト')
        self.tgt.CurColMsgLocal('テキスト')
        self.tgt.CurStsMsgLocal('テキスト')
        self.tgt.WaitLocal(500)
        if self.tgt.mDelegate != None:
            print("TEST CASE10 OK")
        else:
            print("TEST CASE10 NG " + str(self.tgt.mDelegate))

    def test_case11(self):
        self.fresh()
        self.tgt.getmSetting().setmMode(ReversiConst.ReversiConst.DEF_MODE_TWO)
        self.tgt.getmReversi().setMasuCnt(8)
        self.tgt.setmCurColor(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
        before = self.tgt.getmReversi().getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
        self.tgt.reversiPlay(2,4)
        actual = (self.tgt.getmReversi().getMasuSts(2, 4), self.tgt.getmReversi().getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK), self.tgt.getmCurColor())
        expected = (ReversiConst.ReversiConst.REVERSI_STS_BLACK, before + 2, ReversiConst.ReversiConst.REVERSI_STS_WHITE)
        if actual == expected: print("TEST CASE11 OK")
        else: print("TEST CASE11 NG " + str(actual))

    def test_case12(self):
        self.fresh()
        calls = []
        self.tgt.reversiPlayCpu = lambda color, enabled: calls.append((color, enabled)) or 0
        self.tgt.reversiPlaySub(1,ReversiConst.ReversiConst.REVERSI_STS_WHITE)
        if calls == [(ReversiConst.ReversiConst.REVERSI_STS_WHITE, 1)]: print("TEST CASE12 OK")
        else: print("TEST CASE12 NG " + str(calls))

    def test_case13(self):
        self.fresh()
        self.tgt.getmSetting().setmEndAnim(ReversiConst.ReversiConst.DEF_END_ANIM_OFF)
        self.tgt.reversiPlayEnd()
        actual = (self.tgt.getmGameEndSts(), self.tgt.getmPlayLock(), self.recorder.calls[-2:])
        expected = (1, 1, [('GameResult', (0, 1, 2)), ('ViewMsgDlg', ('ゲーム終了', 'プレイヤー1 = 2 プレイヤー2 = 2\n引き分けです。'))])
        if actual == expected: print("TEST CASE13 OK")
        else: print("TEST CASE13 NG " + str(actual))

    def test_case14(self):
        self.fresh()
        self.tgt.getmSetting().setmMode(ReversiConst.ReversiConst.DEF_MODE_TWO)
        self.tgt.reversiPlayPass(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
        expected = [('ViewMsgDlg', ('', 'プレイヤー1はパスです。'))]
        if self.recorder.calls == expected: print("TEST CASE14 OK")
        else: print("TEST CASE14 NG " + str(self.recorder.calls))

    def test_case15(self):
        self.fresh()
        board = self.tgt.getmReversi()
        before = board.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE)
        self.tgt.reversiPlayCpu(ReversiConst.ReversiConst.REVERSI_STS_WHITE,1)
        actual = (board.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE), sum(1 for row in board.getmMasuSts() for cell in row if cell != ReversiConst.ReversiConst.REVERSI_STS_NONE))
        if actual == (before + 2, 5): print("TEST CASE15 OK")
        else: print("TEST CASE15 NG " + str(actual))

    def test_case16(self):
        self.fresh()
        self.tgt.drawUpdate(ReversiConst.ReversiConst.DEF_ASSIST_ON)
        names = [call[0] for call in self.recorder.calls]
        actual = (names.count('DrawSingle'), names[-2:])
        if actual == (64, ['CurColMsg', 'CurStsMsg']): print("TEST CASE16 OK")
        else: print("TEST CASE16 NG " + str(actual))

    def test_case17(self):
        self.fresh()
        self.tgt.drawUpdateForcibly(ReversiConst.ReversiConst.DEF_ASSIST_ON)
        names = [call[0] for call in self.recorder.calls]
        actual = (names.count('DrawSingle'), names[-2:])
        if actual == (128, ['CurColMsg', 'CurStsMsg']): print("TEST CASE17 OK")
        else: print("TEST CASE17 NG " + str(actual))

    def test_case18(self):
        self.fresh()
        self.tgt.setmCurColor(ReversiConst.ReversiConst.REVERSI_STS_WHITE)
        self.tgt.reset()
        actual = (self.tgt.getmCurColor(), self.tgt.getmGameEndSts(), self.tgt.getmReversi().getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK), self.tgt.getmReversi().getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE), self.tgt.getmPlayLock())
        expected = (ReversiConst.ReversiConst.REVERSI_STS_BLACK, 0, 2, 2, 0)
        if actual == expected: print("TEST CASE18 OK")
        else: print("TEST CASE18 NG " + str(actual))

    def test_case19(self):
        self.fresh()
        self.tgt.getmSetting().setmEndAnim(ReversiConst.ReversiConst.DEF_END_ANIM_ON)
        ret = self.tgt.gameEndAnimExec()
        actual = (ret, self.recorder.calls[:3], self.tgt.getmReversi().getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK), self.tgt.getmReversi().getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE))
        expected = (0, [('CurColMsg', ('',)), ('CurStsMsg', ('',)), ('Wait', (self.tgt.getmSetting().getmEndInterVal(),))], 2, 2)
        if actual == expected: print("TEST CASE19 OK")
        else: print("TEST CASE19 NG " + str(actual))

    def test_case20(self):
        self.fresh()
        self.tgt.sendDrawMsg(2,4)
        if self.recorder.calls == [('DrawSingle', (2, 4, 0, 0, '0'))]: print("TEST CASE20 OK")
        else: print("TEST CASE20 NG " + str(self.recorder.calls))

    def test_case21(self):
        self.fresh()
        self.tgt.sendDrawInfoMsg(2,4)
        if self.recorder.calls == [('DrawSingle', (2, 4, 0, 0, '0'))]: print("TEST CASE21 OK")
        else: print("TEST CASE21 NG " + str(self.recorder.calls))

    def test_case22(self):
        self.fresh()
        self.tgt.execMessage(ReversiConst.ReversiConst.LC_MSG_ERASE_ALL, None)
        actual = (len(self.recorder.calls), self.recorder.calls[0], self.recorder.calls[-1])
        expected = (64, ('DrawSingle', (0, 0, 0, 0, '0')), ('DrawSingle', (7, 7, 0, 0, '0')))
        if actual == expected: print("TEST CASE22 OK")
        else: print("TEST CASE22 NG " + str(actual))

    # Player 1 has no move after these, so player 2 plays twice.
    def marks_after_pass(self, assist):
        self.fresh()
        setting = ReversiSetting.ReversiSetting()
        setting.setmMode(ReversiConst.ReversiConst.DEF_MODE_TWO)
        setting.setmAssist(assist)
        setting.setmMasuCnt(6)
        self.tgt.setmSetting(setting)
        self.tgt.reset()
        for y, x in ((3, 1), (4, 3), (5, 4), (5, 3), (4, 4), (4, 5), (2, 4), (5, 5)):
            self.recorder.calls.clear()
            self.tgt.reversiPlay(y, x)
        messages = [args[1] for name, args in self.recorder.calls if name == 'ViewMsgDlg']
        marks = {}
        for name, args in self.recorder.calls:
            if name == 'DrawSingle': marks[args[:2]] = args[3]
        return (messages, self.tgt.getmCurColor(), sorted(square for square, back in marks.items() if back != 0))

    def test_case23(self):
        actual = self.marks_after_pass(ReversiConst.ReversiConst.DEF_ASSIST_ON)
        expected = (['プレイヤー1はパスです。'], ReversiConst.ReversiConst.REVERSI_STS_WHITE, [(1, 1), (1, 3), (2, 1)])
        if actual == expected: print("TEST CASE23 OK")
        else: print("TEST CASE23 NG " + str(actual))

    def test_case24(self):
        actual = self.marks_after_pass(ReversiConst.ReversiConst.DEF_ASSIST_OFF)
        expected = (['プレイヤー1はパスです。'], ReversiConst.ReversiConst.REVERSI_STS_WHITE, [])
        if actual == expected: print("TEST CASE24 OK")
        else: print("TEST CASE24 NG " + str(actual))


obj = ReversiPlayTest()
obj.test_case1()
obj.test_case2()
obj.test_case3()
obj.test_case4()
obj.test_case5()
obj.test_case6()
obj.test_case7()
obj.test_case8()
obj.test_case9()
obj.test_case10()
obj.test_case11()
obj.test_case12()
obj.test_case13()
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
