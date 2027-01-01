################################################################################
#	@file			ReversiHistory.py
#	@brief			リバーシ履歴クラス実装ファイル
#	@author			Yuta Yoshinaga
#	@date			2018.11.06
#	$Version:		$
#	$Revision:		$
#
# (c) 2018 Yuta Yoshinaga.
#
# Released under the MIT License. See the LICENSE file for details.
#
################################################################################

from .ReversiPoint import ReversiPoint

################################################################################
#	@class		ReversiHistory
#	@brief		リバーシ履歴クラス
#
################################################################################


class ReversiHistory:

    ############################################################################
    #	@brief			コンストラクタ
    #	@fn				__init__(self)
    #	@author			Yuta Yoshinaga
    #	@date			2014.07.23
    #
    ############################################################################
    def __init__(self):
        ## 着手した座標。
        self.__point: ReversiPoint = ReversiPoint()
        ## 置いた石の色。
        self.__color = 0
        self.reset()

    ############################################################################
    #	@brief			ゲッター
    #	@fn				getPoint(self)
    #	@param[in]		self
    #	@return			ReversiPoint point
    #	@author			Yuta Yoshinaga
    #	@date			2018.04.01
    #
    ############################################################################
    def getPoint(self):
        return self.__point

    ############################################################################
    #	@brief			セッター
    #	@fn				setPoint(self, point)
    #	@param[in]		self
    #	@param[in]		point
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.04.01
    #
    ############################################################################
    def setPoint(self, point):
        self.__point = point

    ############################################################################
    #	@brief			ゲッター
    #	@fn				getColor(self)
    #	@param[in]		self
    #	@return			color
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.06
    #
    ############################################################################
    def getColor(self):
        return self.__color

    ############################################################################
    #	@brief			セッター
    #	@fn				setColor(self, color)
    #	@param[in]		self
    #	@param[in]		color
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.06
    #
    ############################################################################
    def setColor(self, color):
        self.__color = color

    ############################################################################
    #	@brief			リセット
    #	@fn				reset(self)
    #	@param[in]		self
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.06
    #
    ############################################################################
    def reset(self):
        self.__point.x = -1
        self.__point.y = -1
        self.__color = -1

    point = property(getPoint, setPoint) ##< リバーシポイント
    color = property(getColor, setColor) ##< カラー
