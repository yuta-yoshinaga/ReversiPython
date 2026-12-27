################################################################################
#	@file			ReversiPointTest.py
#	@brief			リバーシポイントテストクラス実装ファイル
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

from model import ReversiPoint

################################################################################
#	@class		ReversiPointTest
#	@brief		リバーシポイントテストクラス
#
################################################################################


class ReversiPointTest:

    ############################################################################
    #	@brief			コンストラクタ
    #	@fn				__init__(self)
    #	@return			ありません
    #	@author			Yuta Yoshinaga
    #	@date			2018.11.06
    #
    ############################################################################
    def __init__(self):
        self.tgt = ReversiPoint.ReversiPoint()

    def test_case1(self):
        self.tgt.x = 1
        if self.tgt.x == 1:
            print("TEST CASE1 OK")
        else:
            print("TEST CASE1 NG " + str(self.tgt.x))

    def test_case2(self):
        self.tgt.y = 1
        if self.tgt.y == 1:
            print("TEST CASE2 OK")
        else:
            print("TEST CASE2 NG " + str(self.tgt.y))


obj = ReversiPointTest()
obj.test_case1()
obj.test_case2()
