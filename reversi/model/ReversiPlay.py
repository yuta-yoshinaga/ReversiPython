################################################################################
#	@file			ReversiPlay.py
#	@brief			リバーシプレイクラス実装ファイル
#	@author			Yuta Yoshinaga
#	@date			2018.11.13
#	$Version:		$
#	$Revision:		$
#
# Copyright (c) 2018 Yuta Yoshinaga.
#
# Released under the MIT License. See the LICENSE file for details.
#
################################################################################

import random
from . import Reversi
from . import ReversiSetting
from . import ReversiConst
from . import ReversiPoint
from . import ReversiSearch

################################################################################
#	@class		ReversiPlay
#	@brief		リバーシプレイクラス
#
################################################################################
class ReversiPlay:

	############################################################################
	#	@brief			コンストラクタ
	#	@fn				__init__(self)
	#	@param[in]		self
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def __init__(self):
		## 盤面。
		self.__mReversi	= Reversi.Reversi(ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL, ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL)
		## 対局の設定。
		self.__mSetting	= ReversiSetting.ReversiSetting()
		## CPU が手を選ぶときの候補の座標（角の隣ではないマス）。
		self.__mCpu		= [0 for i in range(ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL * ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL)]
		## CPU が手を選ぶときの候補の座標（角の隣のマス）。
		self.__mEdge	= [0 for i in range(ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL * ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL)]
		for i in range(ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL * ReversiConst.ReversiConst.DEF_MASU_CNT_MAX_VAL):
			self.__mCpu[i]	= ReversiPoint.ReversiPoint()
			self.__mEdge[i]	= ReversiPoint.ReversiPoint()

		## いま打つ色（0: 対局前、1: 黒、2: 白）。
		self.__mCurColor	= 0
		## 対局が終わっていれば 1、続いていれば 0。
		self.__mGameEndSts	= 0
		## 着手の処理中は 1。その間の着手は受け付けない。
		self.__mPlayLock	= 0
		## 描画命令を受け取る相手。None なら何も送らない。
		self.__mDelegate	= None
		## 待ったを使ったか。使った対局は戦績に数えない。
		self.undone = False

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmReversi()
	#	@param[in]		self
	#	@return			mReversi
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmReversi(self):
		return self.__mReversi

	############################################################################
	#	@brief			セッター
	#	@fn				setmReversi(self, mReversi)
	#	@param[in]		self
	#	@param[in]		mReversi
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmReversi(self, mReversi):
		self.__mReversi = mReversi

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmSetting()
	#	@param[in]		self
	#	@return			mSetting
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmSetting(self):
		return self.__mSetting

	############################################################################
	#	@brief			セッター
	#	@fn				setmSetting(self, mSetting)
	#	@param[in]		self
	#	@param[in]		mSetting
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmSetting(self, mSetting):
		self.__mSetting = mSetting

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmCurColor(self)
	#	@param[in]		self
	#	@return			mCurColor
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmCurColor(self):
		return self.__mCurColor

	############################################################################
	#	@brief			セッター
	#	@fn				setmCurColor(self, mCurColor)
	#	@param[in]		self
	#	@param[in]		mCurColor
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmCurColor(self, mCurColor):
		self.__mCurColor = mCurColor

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmCpu(self)
	#	@param[in]		self
	#	@return			mCpu
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmCpu(self):
		return self.__mCpu

	############################################################################
	#	@brief			セッター
	#	@fn				setmCpu(self, mCpu)
	#	@param[in]		self
	#	@param[in]		mCpu
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmCpu(self, mCpu):
		self.__mCpu = mCpu

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmEdge(self)
	#	@param[in]		self
	#	@return			mEdge
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmEdge(self):
		return self.__mEdge

	############################################################################
	#	@brief			セッター
	#	@fn				setmEdge(self, mEdge)
	#	@param[in]		self
	#	@param[in]		mEdge
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmEdge(self, mEdge):
		self.__mEdge = mEdge

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmGameEndSts(self)
	#	@param[in]		self
	#	@return			mGameEndSts
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmGameEndSts(self):
		return self.__mGameEndSts

	############################################################################
	#	@brief			セッター
	#	@fn				setmGameEndSts(self, mGameEndSts)
	#	@param[in]		self
	#	@param[in]		mGameEndSts
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmGameEndSts(self, mGameEndSts):
		self.__mGameEndSts = mGameEndSts

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmPlayLock(self)
	#	@param[in]		self
	#	@return			mPlayLock
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmPlayLock(self):
		return self.__mPlayLock

	############################################################################
	#	@brief			セッター
	#	@fn				setmPlayLock(self, mPlayLock)
	#	@param[in]		self
	#	@param[in]		mPlayLock
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmPlayLock(self, mPlayLock):
		self.__mPlayLock = mPlayLock

	############################################################################
	#	@brief			ゲッター
	#	@fn				getmDelegate(self)
	#	@param[in]		self
	#	@return			mDelegate
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def getmDelegate(self):
		return self.__mDelegate

	############################################################################
	#	@brief			セッター
	#	@fn				setmDelegate(self, mDelegate)
	#	@param[in]		self
	#	@param[in]		mDelegate
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def setmDelegate(self, mDelegate):
		self.__mDelegate = mDelegate

	############################################################################
	#	@brief			リバーシプレイ
	#	@fn				reversiPlay(self, y, x)
	#	@param[in]		self
	#	@param[in]		y			Y座標
	#	@param[in]		x			X座標
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def reversiPlay(self, y, x):
		update = 0
		cpuEna = 0
		tmpCol = self.__mCurColor
		passFlag = 0

		if (self.__mPlayLock == 1): return
		self.__mPlayLock = 1
		if (self.mReversi.getColorEna(self.__mCurColor) == 0):
			if (self.mReversi.setMasuSts(self.__mCurColor, y, x) == 0):
				if (self.__mSetting.getmAssist() == ReversiConst.ReversiConst.DEF_ASSIST_ON):
					# *** メッセージ送信 ***
					self.execMessage(ReversiConst.ReversiConst.LC_MSG_ERASE_INFO_ALL, None)

				self.sendDrawMsg(y, x)																# 描画
				self.sendLastMove()
				self.drawUpdate(ReversiConst.ReversiConst.DEF_ASSIST_OFF)							# その他コマ描画
				if (self.__mReversi.getGameEndSts() == 0):
					if (tmpCol == ReversiConst.ReversiConst.REVERSI_STS_BLACK):
						tmpCol = ReversiConst.ReversiConst.REVERSI_STS_WHITE
					else:
						tmpCol = ReversiConst.ReversiConst.REVERSI_STS_BLACK

					if (self.__mReversi.getColorEna(tmpCol) == 0):
						if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE):	# CPU対戦
							cpuEna = 1
						else:																		# 二人対戦
							self.__mCurColor = tmpCol
							self.drawUpdate(self.__mSetting.getmAssist())							# 次のプレイヤーコマ描画
					else:
						# *** パスメッセージ ***
						self.reversiPlayPass(tmpCol)
						passFlag = 1
				else:
					# *** ゲーム終了メッセージ ***
					self.reversiPlayEnd()
				update = 1
			else:
				# *** エラーメッセージ ***
				self.ViewMsgDlgLocal('エラー', 'そのマスには置けません。')
		else:
			if (self.__mReversi.getGameEndSts() == 0):
				if (tmpCol == ReversiConst.ReversiConst.REVERSI_STS_BLACK):
					tmpCol = ReversiConst.ReversiConst.REVERSI_STS_WHITE
				else:
					tmpCol = ReversiConst.ReversiConst.REVERSI_STS_BLACK

				if (self.__mReversi.getColorEna(tmpCol) == 0):
					if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE):		# CPU対戦
						update = 1
						cpuEna = 1
					else:																			# 二人対戦
						self.__mCurColor = tmpCol
				else:
					# *** パスメッセージ ***
					self.reversiPlayPass(tmpCol)
					passFlag = 1
			else:
				# *** ゲーム終了メッセージ ***
				self.reversiPlayEnd()

		if (passFlag == 1 and self.__mSetting.getmAssist() == ReversiConst.ReversiConst.DEF_ASSIST_ON):
			# *** 同じプレイヤーが続けて打つので、置ける場所を描き直す ***
			self.execMessage(ReversiConst.ReversiConst.LC_MSG_DRAW_INFO_ALL, None)

		if (update == 1):
			waitTime = 0
			if (cpuEna == 1):
				waitTime = self.__mSetting.getmPlayCpuInterVal()
			self.WaitLocal(waitTime)
			self.reversiPlaySub(cpuEna, tmpCol)
			self.__mPlayLock = 0
		else:
			self.__mPlayLock = 0

	############################################################################
	#	@brief			リバーシプレイサブ
	#	@fn				reversiPlaySub(self, cpuEna, tmpCol)
	#	@param[in]		self
	#	@param[in]		cpuEna
	#	@param[in]		tmpCol
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def reversiPlaySub(self, cpuEna, tmpCol):
		ret = 0
		move_index = 0
		while (True):
			ret = self.reversiPlayCpu(tmpCol, cpuEna, move_index)
			cpuEna = 0
			if (ret == 1):
				move_index += 1
				if (self.__mReversi.getGameEndSts() == 0):
					if (self.__mReversi.getColorEna(self.__mCurColor) != 0):
						# *** パスメッセージ ***
						self.reversiPlayPass(self.__mCurColor)
						cpuEna = 1
				else:
					# *** ゲーム終了メッセージ ***
					self.reversiPlayEnd()
			if (cpuEna == 0):
				break

	############################################################################
	#	@brief			リバーシプレイ終了
	#	@fn				reversiPlayEnd(self)
	#	@param[in]		self
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def reversiPlayEnd(self):
		if (self.__mGameEndSts == 0):
			self.__mGameEndSts = 1
			waitTime = self.gameEndAnimExec()					# 終了アニメ実行
			self.__mPlayLock = 1
			self.WaitLocal(waitTime)
			self.sendResult()

			if (self.__mSetting.getmEndAnim() == ReversiConst.ReversiConst.DEF_END_ANIM_ON):
				# *** メッセージ送信 ***
				self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_COL, None)
				# *** メッセージ送信 ***
				self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_STS, None)

	############################################################################
	#	@brief			リバーシプレイパス
	#	@fn				reversiPlayPass(self, color)
	#	@param[in]		self
	#	@param[in]		color		パス色
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def reversiPlayPass(self, color):
		# *** パスメッセージ ***
		if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE):
			if (color == self.__mCurColor):
				self.ViewMsgDlgLocal('', 'あなたはパスです。')
			else:
				self.ViewMsgDlgLocal('', 'CPUはパスです。')
		else:
			if (color == ReversiConst.ReversiConst.REVERSI_STS_BLACK):
				self.ViewMsgDlgLocal('', 'プレイヤー1はパスです。')
			else:
				self.ViewMsgDlgLocal('', 'プレイヤー2はパスです。')

	############################################################################
	#	@brief			リバーシプレイコンピューター
	#	@fn				reversiPlayCpu(self, color, cpuEna, move_index=0)
	#	@param[in]		self
	#	@param[in]		color		CPU色
	#	@param[in]		cpuEna		CPU有効フラグ
	# 	@param[in]		move_index	続けて打つ CPU の何手目か（0 から）。手が続くほど探索の予算を減らす
	#	@return			CPU が着手したら 1、しなければ 0
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def reversiPlayCpu(self, color, cpuEna, move_index=0):
		update = 0
		setY = 0
		setX = 0

		while (True):
			if (cpuEna == 1):
				cpuEna = 0
				# *** CPU対戦 ***
				if self.__mSetting.getmType() in (ReversiConst.ReversiConst.DEF_TYPE_HARD,
						ReversiConst.ReversiConst.DEF_TYPE_FAIR):
					size = self.__mSetting.getmMasuCnt()
					flat_board = [self.__mReversi.getMasuSts(y, x)
						for y in range(size) for x in range(size)]
					budget = ReversiSearch.level_budget(
						self.__mSetting.getmType(), size, ReversiSearch.cpu_budget(move_index))
					choices = ReversiSearch.ReversiSearch(flat_board, size, budget).best(color)
					if choices:
						setY, setX = random.choice(choices)
						if self.__mReversi.setMasuSts(color, setY, setX) == 0:
							self.sendDrawMsg(setY, setX)
							self.sendLastMove()
							update = 1
					break
				pCnt = self.__mReversi.getPointCnt(color)
				pInfo = self.__mReversi.getPoint(color, random.randint(0, pCnt - 1))
				if (pInfo != None):
					setY = pInfo.getY()
					setX = pInfo.getX()
					if (self.__mSetting.getmType() != ReversiConst.ReversiConst.DEF_TYPE_EASY):
						# 強いコンピューター
						cpuflg0 = 0
						cpuflg1 = 0
						cpuflg2 = 0
						cpuflg3 = 0
						mem = -1
						rcnt1 = 0
						rcnt2 = 0
						kadocnt = 0
						loop = self.__mSetting.getmMasuCnt() * self.__mSetting.getmMasuCnt()
						pcnt = 0
						if (color == ReversiConst.ReversiConst.REVERSI_STS_BLACK):
							othColor = ReversiConst.ReversiConst.REVERSI_STS_WHITE
						else:
							othColor = ReversiConst.ReversiConst.REVERSI_STS_BLACK
						othBet = self.__mReversi.getBetCnt(othColor)				# 対戦相手のコマ数
						for i in range(loop):
							self.__mCpu[i].setX(0)
							self.__mCpu[i].setY (0)
							self.__mEdge[i].setX(0)
							self.__mEdge[i].setY(0)

						for i in range(self.__mSetting.getmMasuCnt()):
							for j in range(self.__mSetting.getmMasuCnt()):
								if (self.__mReversi.getMasuStsEna(color, i, j) != 0):
									# *** 角の一つ手前なら別のとこに格納 *** //
									if (self.__mReversi.getEdgeSideOne(i, j) == 0):
										self.__mEdge[kadocnt].setX(j)
										self.__mEdge[kadocnt].setY(i)
										kadocnt += 1
									else:
										self.__mCpu[rcnt1].setX(j)
										self.__mCpu[rcnt1].setY(i)
										rcnt1 += 1

									if (self.__mSetting.getmType() == ReversiConst.ReversiConst.DEF_TYPE_NOR):
										# *** 角に置けるなら優先的にとらせるため場所を記憶させる ***
										if (self.__mReversi.getEdgeSideZero(i, j) == 0):
											cpuflg1 = 1
											rcnt2 = (rcnt1 - 1)
										# *** 角の二つ手前も優先的にとらせるため場所を記憶させる ***
										if (cpuflg1 == 0):
											if (self.__mReversi.getEdgeSideTwo(i, j) == 0):
												cpuflg2 = 1
												rcnt2 = (rcnt1 - 1)
										# *** 角の三つ手前も優先的にとらせるため場所を記憶させる ***
										if (cpuflg1 == 0 and cpuflg2 == 0):
											if (self.__mReversi.getEdgeSideThree(i, j) == 0):
												cpuflg0 = 1
												rcnt2 = (rcnt1 - 1)
									# *** パーフェクトゲームなら ***
									if (self.__mReversi.getMasuStsCnt(color, i, j) == othBet):
										setY = i
										setX = j
										pcnt = 1

						if (pcnt == 0):
							if (rcnt1 != 0):
								for i in range(rcnt1):
									if (self.__mReversi.getMasuStsEna(color, self.__mCpu[i].getY(), self.__mCpu[i].getX()) == 2):
										mem = i
								if (mem == -1): mem = random.randint(0, rcnt1 - 1)
							elif (kadocnt != 0):
								for i in range(kadocnt):
									if (self.__mReversi.getMasuStsEna(color, self.__mEdge[i].getY(), self.__mEdge[i].getX()) == 2):
										mem = i
								if (mem == -1): mem = random.randint(0, kadocnt - 1)
								for i in range(kadocnt):
									if (self.__mReversi.checkEdge(color, self.__mEdge[i].getY(), self.__mEdge[i].getX()) != 0):
										if ((cpuflg0 == 0) and (cpuflg1 == 0) and (cpuflg2 == 0)):
											cpuflg3 = 1
											rcnt2 = i
							if ((cpuflg1 == 0) and (cpuflg2 == 0) and (cpuflg0 == 0) and (cpuflg3 == 0)):
								rcnt2 = mem
							if (rcnt1 != 0):
								setY = self.__mCpu[rcnt2].getY()
								setX = self.__mCpu[rcnt2].getX()
							elif (kadocnt != 0):
								setY = self.__mEdge[rcnt2].getY()
								setX = self.__mEdge[rcnt2].getX()

					if (self.__mReversi.setMasuSts(color, setY, setX) == 0):
						self.sendDrawMsg(setY, setX)								# 描画
						self.sendLastMove()
						update = 1
			else:
				break

		if (update == 1):
			self.drawUpdate(ReversiConst.ReversiConst.DEF_ASSIST_OFF)
			if (self.__mSetting.getmAssist() == ReversiConst.ReversiConst.DEF_ASSIST_ON):
				# *** メッセージ送信 ***
				self.execMessage(ReversiConst.ReversiConst.LC_MSG_DRAW_INFO_ALL, None)
		return update

	############################################################################
	#	@brief			マス描画更新
	#	@fn				drawUpdate(self, assist)
	#	@param[in]		self
	#	@param[in]		assist	アシスト設定
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def drawUpdate(self, assist):
		if (assist == ReversiConst.ReversiConst.DEF_ASSIST_ON):
			for i in range(self.__mSetting.getmMasuCnt()):
				for j in range(self.__mSetting.getmMasuCnt()):
					self.sendDrawInfoMsg(i, j)

		waitTime = self.__mSetting.getmPlayDrawInterVal()
		for i in range(self.__mSetting.getmMasuCnt()):
			for j in range(self.__mSetting.getmMasuCnt()):
				if(self.__mReversi.getMasuSts(i,j) != self.__mReversi.getMasuStsOld(i,j)):
					self.WaitLocal(waitTime)
					self.sendDrawMsg(i, j)

		# *** メッセージ送信 ***
		self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_COL, None)
		# *** メッセージ送信 ***
		self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_STS, None)

	############################################################################
	#	@brief			マス描画強制更新
	#	@fn				drawUpdateForcibly(self, assist)
	#	@param[in]		self
	#	@param[in]		assist	アシスト設定
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def drawUpdateForcibly(self, assist):
		if assist == ReversiConst.ReversiConst.DEF_ASSIST_ON:
			self.execMessage(ReversiConst.ReversiConst.LC_MSG_DRAW_ALL, None)
			self.execMessage(ReversiConst.ReversiConst.LC_MSG_DRAW_INFO_ALL, None)
		else:
			self.execMessage(ReversiConst.ReversiConst.LC_MSG_ERASE_INFO_ALL, None)
		self.sendLastMove()
		self.sendMoves()
		self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_COL, None)
		self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_STS, None)

	############################################################################
	#	@brief			ゲームの速さと盤の大きさから、描画・CPU・終了アニメーションの待ち時間を決める
	#	@fn			setSpeedIntervals(self)
	#	@param[in]		self
	#	@return			ありません
	#
	############################################################################
	def setSpeedIntervals(self):
		speed = self.__mSetting.getmGameSpd()
		if speed == ReversiConst.ReversiConst.DEF_GAME_SPD_FAST:
			self.__mSetting.setmPlayDrawInterVal(ReversiConst.ReversiConst.DEF_GAME_SPD_FAST_VAL)
			self.__mSetting.setmPlayCpuInterVal(ReversiConst.ReversiConst.DEF_GAME_SPD_FAST_VAL2)
		elif speed == ReversiConst.ReversiConst.DEF_GAME_SPD_MID:
			self.__mSetting.setmPlayDrawInterVal(ReversiConst.ReversiConst.DEF_GAME_SPD_MID_VAL)
			self.__mSetting.setmPlayCpuInterVal(ReversiConst.ReversiConst.DEF_GAME_SPD_MID_VAL2)
		else:
			self.__mSetting.setmPlayDrawInterVal(ReversiConst.ReversiConst.DEF_GAME_SPD_SLOW_VAL)
			self.__mSetting.setmPlayCpuInterVal(ReversiConst.ReversiConst.DEF_GAME_SPD_SLOW_VAL2)
		end_interval = ReversiConst.ReversiConst.DEF_GAME_SPD_SLOW_END
		if speed == ReversiConst.ReversiConst.DEF_GAME_SPD_FAST:
			end_interval = ReversiConst.ReversiConst.DEF_GAME_SPD_FAST_END
		elif speed == ReversiConst.ReversiConst.DEF_GAME_SPD_MID:
			end_interval = ReversiConst.ReversiConst.DEF_GAME_SPD_MID_END
		self.__mSetting.setmEndDrawInterVal(end_interval // (self.__mSetting.getmMasuCnt() ** 2))

	############################################################################
	#	@brief			リセット処理
	#	@fn				reset(self)
	#	@param[in]		self
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def reset(self):
		self.setSpeedIntervals()

		self.__mCurColor = self.__mSetting.getmPlayer()
		if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_TWO): self.__mCurColor = ReversiConst.ReversiConst.REVERSI_STS_BLACK

		self.__mReversi.setMasuCnt(self.__mSetting.getmMasuCnt())										# マスの数設定

		self.__mReversi.reset()
		if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE):
			if (self.__mCurColor == ReversiConst.ReversiConst.REVERSI_STS_WHITE):
				pCnt = self.__mReversi.getPointCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
				pInfo = self.__mReversi.getPoint(ReversiConst.ReversiConst.REVERSI_STS_BLACK, random.randint(0, pCnt - 1))
				if (pInfo != None):
					self.__mReversi.setMasuSts(ReversiConst.ReversiConst.REVERSI_STS_BLACK, pInfo.getY(), pInfo.getX())

		self.__mPlayLock = 1
		self.__mGameEndSts = 0
		self.undone = False

		self.drawUpdateForcibly(self.__mSetting.getmAssist())

		# *** 終了通知 ***
		# *** メッセージ送信 ***
		self.execMessage(ReversiConst.ReversiConst.LC_MSG_DRAW_END, None)

	############################################################################
	#	@brief			ゲーム終了アニメーション
	#	@fn				gameEndAnimExec(self)
	#	@param[in]		self
	#	@return			ウェイト時間
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def gameEndAnimExec(self):
		bCnt = 0
		wCnt = 0
		ret = 0

		if (self.__mSetting.getmEndAnim() == ReversiConst.ReversiConst.DEF_END_ANIM_ON):
			bCnt = self.__mReversi.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
			wCnt = self.__mReversi.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE)

			# *** 色、コマ数表示消去 ***
			# *** メッセージ送信 ***
			self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_COL_ERASE, None)
			# *** メッセージ送信 ***
			self.execMessage(ReversiConst.ReversiConst.LC_MSG_CUR_STS_ERASE, None)

			self.WaitLocal(self.__mSetting.getmEndInterVal())
			# *** マス消去 ***
			for i in range(self.__mSetting.getmMasuCnt()):
				for j in range(self.__mSetting.getmMasuCnt()):
					self.__mReversi.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_NONE, i, j)

			# *** メッセージ送信 ***
			self.execMessage(ReversiConst.ReversiConst.LC_MSG_ERASE_ALL, None)
			self.sendLastMove()

			# *** マス描画 ***
			bCnt2 = 0
			wCnt2 = 0
			bEnd = 0
			wEnd = 0
			for i in range(self.__mSetting.getmMasuCnt()):
				for j in range(self.__mSetting.getmMasuCnt()):
					if (bCnt2 < bCnt):
						bCnt2 += 1
						self.__mReversi.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_BLACK, i, j)
						self.sendDrawMsg(i, j)
					else:
						bEnd = 1
					
					if (wCnt2 < wCnt):
						wCnt2 += 1
						self.__mReversi.setMasuStsForcibly(ReversiConst.ReversiConst.REVERSI_STS_WHITE, (self.__mSetting.getmMasuCnt() - 1) - i, (self.__mSetting.getmMasuCnt() - 1) - j)
						self.sendDrawMsg((self.__mSetting.getmMasuCnt() - 1) - i, (self.__mSetting.getmMasuCnt() - 1) - j)
					else:
						wEnd = 1

					if (bEnd == 1 and wEnd == 1):
						break
					else:
						self.WaitLocal(self.__mSetting.getmEndDrawInterVal())
			ret = 0
		return ret

	############################################################################
	#	@brief			描画メッセージ送信
	#	@fn				sendDrawMsg(self, y, x)
	#	@param[in]		self
	#	@param[in]		y			Y座標
	#	@param[in]		x			X座標
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def sendDrawMsg(self, y, x):
		mTmpPoint = ReversiPoint.ReversiPoint()
		mTmpPoint.setY(y)
		mTmpPoint.setX(x)
		# *** メッセージ送信 ***
		self.execMessage(ReversiConst.ReversiConst.LC_MSG_DRAW, mTmpPoint)

	############################################################################
	#	@brief			情報描画メッセージ送信
	#	@fn				sendDrawInfoMsg(self, y, x)
	#	@param[in]		self
	#	@param[in]		y			Y座標
	#	@param[in]		x			X座標
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def sendDrawInfoMsg(self, y, x):
		mTmpPoint = ReversiPoint.ReversiPoint()
		mTmpPoint.setY(y)
		mTmpPoint.setX(x)
		# *** メッセージ送信 ***
		self.execMessage(ReversiConst.ReversiConst.LC_MSG_DRAW_INFO, mTmpPoint)

	############################################################################
	#	@brief			メッセージ
	#	@fn				execMessage(self, what, obj)
	#	@param[in]		self
	#	@param[in]		what
	#	@param[in]		obj
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def execMessage(self, what, obj):
		dMode = 0
		dBack = 0
		dCnt = 0
		if (what == ReversiConst.ReversiConst.LC_MSG_DRAW):
			# *** マス描画 ***
			msgPoint = obj
			dMode = self.__mReversi.getMasuSts(msgPoint.getY(), msgPoint.getX())
			dBack = self.__mReversi.getMasuStsEna(self.__mCurColor, msgPoint.getY(), msgPoint.getX())
			dCnt = self.__mReversi.getMasuStsCnt(self.__mCurColor, msgPoint.getY(), msgPoint.getX())
			self.DrawSingleLocal(msgPoint.getY(), msgPoint.getX(), dMode, dBack, str(dCnt))
		elif (what == ReversiConst.ReversiConst.LC_MSG_ERASE):
			# *** マス消去 ***
			msgPoint = obj
			self.DrawSingleLocal(msgPoint.getY(), msgPoint.getX(), 0, 0, '0')
		elif (what == ReversiConst.ReversiConst.LC_MSG_DRAW_INFO):
			# *** マス情報描画 ***
			msgPoint = obj
			dMode = self.__mReversi.getMasuSts(msgPoint.getY(), msgPoint.getX())
			dBack = self.__mReversi.getMasuStsEna(self.__mCurColor, msgPoint.getY(), msgPoint.getX())
			dCnt = self.__mReversi.getMasuStsCnt(self.__mCurColor, msgPoint.getY(), msgPoint.getX())
			self.DrawSingleLocal(msgPoint.getY(), msgPoint.getX(), dMode, dBack, str(dCnt))
		elif (what == ReversiConst.ReversiConst.LC_MSG_ERASE_INFO):
			# *** マス情報消去 ***
			msgPoint = obj
			dMode = self.__mReversi.getMasuSts(msgPoint.getY(), msgPoint.getX())
			self.DrawSingleLocal(msgPoint.getY(), msgPoint.getX(), dMode, 0, '0')
		elif (what == ReversiConst.ReversiConst.LC_MSG_DRAW_ALL):
			# *** 全マス描画 ***
			for i in range(self.__mSetting.getmMasuCnt()):
				for j in range(self.__mSetting.getmMasuCnt()):
					dMode = self.__mReversi.getMasuSts(i, j)
					dBack = self.__mReversi.getMasuStsEna(self.__mCurColor, i, j)
					dCnt = self.__mReversi.getMasuStsCnt(self.__mCurColor, i, j)
					self.DrawSingleLocal(i, j, dMode, dBack, str(dCnt))
		elif (what == ReversiConst.ReversiConst.LC_MSG_ERASE_ALL):
			# *** 全マス消去 ***
			for i in range(self.__mSetting.getmMasuCnt()):
				for j in range(self.__mSetting.getmMasuCnt()):
					self.DrawSingleLocal(i, j, 0, 0, '0')
		elif (what == ReversiConst.ReversiConst.LC_MSG_DRAW_INFO_ALL):
			# *** 全マス情報描画 ***
			for i in range(self.__mSetting.getmMasuCnt()):
				for j in range(self.__mSetting.getmMasuCnt()):
					dMode = self.__mReversi.getMasuSts(i, j)
					dBack = self.__mReversi.getMasuStsEna(self.__mCurColor, i, j)
					dCnt = self.__mReversi.getMasuStsCnt(self.__mCurColor, i, j)
					self.DrawSingleLocal(i, j, dMode, dBack, str(dCnt))
		elif (what == ReversiConst.ReversiConst.LC_MSG_ERASE_INFO_ALL):
			# *** 全マス情報消去 ***
			for i in range(self.__mSetting.getmMasuCnt()):
				for j in range(self.__mSetting.getmMasuCnt()):
					dMode = self.__mReversi.getMasuSts(i, j)
					self.DrawSingleLocal(i, j, dMode, 0, '0')
		elif (what == ReversiConst.ReversiConst.LC_MSG_DRAW_END):
			self.__mPlayLock = 0
		elif (what == ReversiConst.ReversiConst.LC_MSG_CUR_COL):
			tmpStr = ''
			if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE):
				if (self.__mCurColor == ReversiConst.ReversiConst.REVERSI_STS_BLACK):
					tmpStr = 'あなたはプレイヤー1です '
				else:
					tmpStr = 'あなたはプレイヤー2です '
			else:
				if (self.__mCurColor == ReversiConst.ReversiConst.REVERSI_STS_BLACK):
					tmpStr = 'プレイヤー1の番です '
				else:
					tmpStr = 'プレイヤー2の番です '
			self.CurColMsgLocal(tmpStr)
		elif (what == ReversiConst.ReversiConst.LC_MSG_CUR_COL_ERASE):
			self.CurColMsgLocal('')
		elif (what == ReversiConst.ReversiConst.LC_MSG_CUR_STS):
			tmpStr = 'プレイヤー1 = ' + str(self.__mReversi.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK)) + ' プレイヤー2 = ' + str(self.__mReversi.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE))
			self.CurStsMsgLocal(tmpStr)
		elif (what == ReversiConst.ReversiConst.LC_MSG_CUR_STS_ERASE):
			self.CurStsMsgLocal('')
		#elif (what == ReversiConst.ReversiConst.LC_MSG_MSG_DLG):
		#elif (what == ReversiConst.ReversiConst.LC_MSG_DRAW_ALL_RESET):

	############################################################################
	#	@brief			メッセージダイアログ
	#	@fn				ViewMsgDlgLocal(self, title , msg)
	#	@param[in]		self
	#	@param[in]		title	タイトル
	#	@param[in]		msg		メッセージ
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def ViewMsgDlgLocal(self, title , msg):
		if(self.__mDelegate != None):
			self.__mDelegate.ViewMsgDlg(title, msg)

	############################################################################
	#	@brief			1マス描画
	#	@fn				DrawSingleLocal(self, y, x, sts, bk, text)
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
	def DrawSingleLocal(self, y, x, sts, bk, text):
		if(self.__mDelegate != None):
			self.__mDelegate.DrawSingle(y, x, sts, bk, text)

	############################################################################
	#	@brief			現在の色メッセージ
	#	@fn				CurColMsgLocal(self, text)
	#	@param[in]		self
	#	@param[in]		text	テキスト
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def CurColMsgLocal(self, text):
		if(self.__mDelegate != None):
			self.__mDelegate.CurColMsg(text)

	############################################################################
	#	@brief			現在のステータスメッセージ
	#	@fn				CurStsMsgLocal(self, text)
	#	@param[in]		self
	#	@param[in]		text	テキスト
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def CurStsMsgLocal(self, text):
		if(self.__mDelegate != None):
			self.__mDelegate.CurStsMsg(text)

	############################################################################
	#	@brief			ウェイト
	#	@fn				WaitLocal(self, time)
	#	@param[in]		self
	#	@param[in]		time	ウェイト時間(msec)
	#	@return			ありません
	#	@author			Yuta Yoshinaga
	#	@date			2018.11.13
	#
	############################################################################
	def WaitLocal(self, time):
		if(self.__mDelegate != None):
			self.__mDelegate.Wait(time)

	############################################################################
	#	@brief			これまでの着手を返す
	#	@fn			moves(self)
	#	@param[in]		self
	#	@return			(Y座標, X座標) の一覧
	#
	############################################################################
	def moves(self):
		moves = []
		for i in range(self.__mReversi.getHistoryCnt()):
			history = self.__mReversi.getHistory(i)
			point = history.getPoint()
			moves.append((point.getY(), point.getX()))
		return moves

	def sessionState(self):
		"""Return what a session needs besides the setting to resume without replaying the moves."""
		return {
			'board': self.__mReversi.sessionState(),
			'turn': self.__mCurColor,
			'end': self.__mGameEndSts,
			'lock': self.__mPlayLock,
			'undone': self.undone,
		}

	@classmethod
	def fromSessionState(cls, state):
		"""Build a game from validated session fields."""
		play = cls()
		setting = ReversiSetting.ReversiSetting()
		for name, value in state['setting'].items():
			setattr(setting, name, value)
		play.__mSetting = setting
		play.__mReversi.setMasuCnt(setting.getmMasuCnt())
		board_state = state['board']
		play.__mReversi.restoreSessionState(board_state['board'], board_state['old'], board_state['moves'])
		play.__mCurColor = state['turn']
		play.__mGameEndSts = state['end']
		play.__mPlayLock = state['lock']
		play.undone = state['undone']
		return play

	############################################################################
	#	@brief			対局が終わっているかを返す
	#	@fn			ended(self)
	#	@param[in]		self
	#	@return			終わっていれば True
	#
	############################################################################
	def ended(self):
		return self.__mGameEndSts != 0

	############################################################################
	#	@brief			設定を変えても、いまの対局を続けられるかを返す。相手・強さ・手番・盤の大きさが同じなら続けられる
	#	@fn			canContinue(self, setting)
	#	@param[in]		self
	#	@param[in]		setting	新しい設定
	#	@return			続けられるなら True。終わった対局は False
	#
	############################################################################
	def canContinue(self, setting):
		fields = ('Mode', 'Type', 'Player', 'MasuCnt')
		return not self.ended() and all(
			getattr(self.__mSetting, 'm' + field) == getattr(setting, 'm' + field)
			for field in fields
		)

	############################################################################
	#	@brief			最後に置いたマスを送る。着手がないときと、終了アニメーションで石を並べ直したあとは (-1, -1) を送る
	#	@fn			sendLastMove(self)
	#	@param[in]		self
	#	@return			ありません
	#
	############################################################################
	def sendLastMove(self):
		y, x = -1, -1
		sorted_board = self.ended() and self.__mSetting.getmEndAnim() == ReversiConst.ReversiConst.DEF_END_ANIM_ON
		if self.__mReversi.getHistoryCnt() > 0 and not sorted_board:
			point = self.__mReversi.getHistory(self.__mReversi.getHistoryCnt() - 1).getPoint()
			y, x = point.getY(), point.getX()
		if self.__mDelegate is not None:
			self.__mDelegate.LastMove(y, x)

	############################################################################
	#	@brief			棋譜と、待ったができるかを送る
	#	@fn			sendMoves(self)
	#	@param[in]		self
	#	@return			ありません
	#
	############################################################################
	def sendMoves(self):
		moves = []
		for i in range(self.__mReversi.getHistoryCnt()):
			history = self.__mReversi.getHistory(i)
			point = history.getPoint()
			moves.append(str(history.getColor()) + chr(ord('a') + point.getX()) + str(point.getY() + 1))
		can_undo = self.__mGameEndSts == 0 and self.movesToKeep() is not None
		if self.__mDelegate is not None:
			self.__mDelegate.Moves(' '.join(moves), can_undo)

	############################################################################
	#	@brief			いまの盤面を全部描き直す。終わった対局なら結果も送る
	#	@fn			redraw(self)
	#	@param[in]		self
	#	@return			ありません
	#
	############################################################################
	def redraw(self):
		assist = ReversiConst.ReversiConst.DEF_ASSIST_OFF if self.ended() else self.__mSetting.getmAssist()
		self.drawUpdateForcibly(assist)
		if self.ended():
			self.sendResult()

	############################################################################
	#	@brief			待ったをしたときに残す着手を返す。二人対戦は 1 手、CPU 戦は自分の直前の手まで戻る
	#	@fn			movesToKeep(self)
	#	@param[in]		self
	#	@return			残す着手の履歴の一覧。戻せる手がなければ None
	#
	############################################################################
	def movesToKeep(self):
		history = [self.__mReversi.getHistory(i) for i in range(self.__mReversi.getHistoryCnt())]
		for index in range(len(history) - 1, -1, -1):
			if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_TWO or
				history[index].getColor() == self.__mCurColor):
				return history[:index]
		return None

	############################################################################
	#	@brief			待ったをして盤面を描き直す。戻せる手がないときや、対局が終わっているときは描き直すだけ
	#	@fn			undo(self)
	#	@param[in]		self
	#	@return			ありません
	#
	############################################################################
	def undo(self):
		if not self.ended():
			history = self.movesToKeep()
			if history is not None:
				moves = [(entry.getPoint().getY(), entry.getPoint().getX()) for entry in history]
				self.replayReversiPlay(self.__mSetting, moves, True, self)
		self.redraw()

	############################################################################
	#	@brief			最初の盤面から着手をやり直す。打てない手があれば ValueError
	#	@fn			replay(self, moves)
	#	@param[in]		self
	#	@param[in]		moves	(Y座標, X座標) の一覧
	#	@return			次に打つ色
	#
	############################################################################
	def replay(self, moves):
		self.__mReversi.reset()
		turn = ReversiConst.ReversiConst.REVERSI_STS_BLACK
		for index, move in enumerate(moves):
			if not isinstance(move, (tuple, list)) or len(move) != 2 or any(type(value) is not int for value in move):
				raise ValueError('invalid move at index ' + str(index))
			y, x = move
			if (y < 0 or x < 0 or y >= self.__mSetting.getmMasuCnt() or
					x >= self.__mSetting.getmMasuCnt()):
				raise ValueError('move out of range at index ' + str(index))
			if self.__mReversi.getColorEna(turn) != 0:
				turn = 3 - turn
			if self.__mReversi.setMasuSts(turn, y, x) != 0:
				raise ValueError('illegal move at index ' + str(index))
			turn = 3 - turn
		if self.__mReversi.getColorEna(turn) != 0:
			turn = 3 - turn
		return turn

	@classmethod
	############################################################################
	#	@brief			設定と着手から、進行中の対局を作る。不正な値や、プレイヤーの番でない局面なら ValueError
	#	@fn			replayReversiPlay(cls, setting, moves, undone=False, game=None)
	#	@param[in]		cls
	#	@param[in]		setting	対局の設定
	#	@param[in]		moves	(Y座標, X座標) の一覧
	#	@param[in]		undone	待ったを使った対局なら True
	#	@param[in]		game	書き換える対局。None なら新しく作る
	#	@return			その着手まで進めた対局
	#
	############################################################################
	def replayReversiPlay(cls, setting, moves, undone=False, game=None):
		if type(setting) is not ReversiSetting.ReversiSetting:
			raise ValueError('invalid setting')
		values = (
			setting.getmMode(), setting.getmType(), setting.getmPlayer(), setting.getmAssist(),
			setting.getmGameSpd(), setting.getmEndAnim(), setting.getmMasuCnt(),
		)
		if (any(type(value) is not int for value in values) or values[0] not in (0, 1) or
				values[1] not in (0, 1, 2, 3) or values[2] not in (1, 2) or
				values[3] not in (0, 1) or values[4] not in (0, 1, 2) or
				values[5] not in (0, 1) or values[6] < 6 or values[6] > 20):
			raise ValueError('invalid setting')
		if not isinstance(moves, (list, tuple)):
			raise ValueError('invalid moves')
		play = game if game is not None else cls()
		play.__mSetting = setting
		play.__mReversi.setMasuCnt(setting.getmMasuCnt())
		turn = play.replay(moves)
		if (play.__mReversi.getGameEndSts() != 0 or
				(setting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE and turn != setting.getmPlayer()) or
				play.__mReversi.getColorEna(turn) != 0):
			raise ValueError('invalid turn')
		play.__mCurColor = turn
		play.__mGameEndSts = 0
		play.undone = bool(undone)
		return play

	############################################################################
	#	@brief			1 手打ち、棋譜を送る
	#	@fn			play(self, y, x)
	#	@param[in]		self
	#	@param[in]		y	Y座標
	#	@param[in]		x	X座標
	#	@return			ありません
	#
	############################################################################
	def play(self, y, x):
		self.reversiPlay(y, x)
		self.sendMoves()

	############################################################################
	#	@brief			勝敗と石の数を送る。待ったを使った CPU 戦は戦績に数えない
	#	@fn			sendResult(self)
	#	@param[in]		self
	#	@return			ありません
	#
	############################################################################
	def sendResult(self):
		black = self.__mReversi.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_BLACK)
		white = self.__mReversi.getBetCnt(ReversiConst.ReversiConst.REVERSI_STS_WHITE)
		winner = ReversiConst.ReversiConst.REVERSI_STS_NONE
		if black != white:
			winner = ReversiConst.ReversiConst.REVERSI_STS_BLACK if black > white else ReversiConst.ReversiConst.REVERSI_STS_WHITE
		player = 0
		level = 0
		if (self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE and
				not self.undone):
			player = self.__mSetting.getmPlayer()
			level = self.__mSetting.getmType()
		if winner == ReversiConst.ReversiConst.REVERSI_STS_NONE:
			text = '引き分けです。'
		elif self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_TWO:
			text = 'プレイヤー' + str(winner) + 'の勝ちです。'
		elif winner == self.__mCurColor:
			text = 'あなたの勝ちです。'
		else:
			text = 'あなたの負けです。'
		if self.__mSetting.getmMode() == ReversiConst.ReversiConst.DEF_MODE_ONE and self.undone:
			text += '\n待ったを使ったので、戦績には数えません。'
		if self.__mDelegate is not None:
			self.__mDelegate.GameResult(winner, player, level)
			self.ViewMsgDlgLocal(
				'ゲーム終了',
				'プレイヤー1 = ' + str(black) + ' プレイヤー2 = ' + str(white) + '\n' + text,
			)

	mReversi = property(getmReversi, setmReversi)					##< リバーシクラス
	mSetting = property(getmSetting, setmSetting)					##< リバーシ設定クラス
	mCurColor = property(getmCurColor, setmCurColor)				##< 現在の色
	mCpu = property(getmCpu, setmCpu)								##< CPU用ワーク
	mEdge = property(getmEdge, setmEdge)							##< CPU用角マスワーク
	mGameEndSts = property(getmGameEndSts, setmGameEndSts)			##< ゲーム終了ステータス
	mPlayLock = property(getmPlayLock, setmPlayLock)				##< プレイロック
	mDelegate = property(getmDelegate, setmDelegate)				##< デリゲート
