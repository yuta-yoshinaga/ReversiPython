"""盤面のコピーを使う、予算制限付きリバーシ探索。"""

## 1 手の探索で調べるマスの数の上限。reversigo は 30 万。Python では 30 万にすると応答の時間が 3〜4 倍になるので、少なくしている。
_SEARCH_BUDGET = 100_000
## 「やや強い」の、盤の 1 マスあたりの探索の上限。
_FAIR_BUDGET_PER_SQUARE = 100
## どの評価値よりも大きい値。
_INFINITY = 1 << 30
## 終局した局面で、石 1 つの差につける評価値。途中の局面の評価より必ず重くする。
_STONE_VALUE = 100_000


class ReversiSearch:
	"""角と終局の石差を重視し、予算内で先読みする。"""

	############################################################################
	#	@brief			探索用に盤面をコピーし、マスを評価の高い順に並べる
	#	@fn			__init__(self, board, size, budget)
	#	@param[in]		self
	#	@param[in]		board	左上から順に並べた各マスの石（0: なし、1: 黒、2: 白）
	#	@param[in]		size	縦横のマス数
	#	@param[in]		budget	調べるマスの数の上限
	#
	############################################################################
	def __init__(self, board, size, budget):
		# 盤のコピーを番兵で囲み、探索中の着手を安全に戻す。
		## 番兵を含めた 1 行の長さ。
		self.width = size + 2
		## 番兵（-1）で囲んだ盤面。
		self.board = [-1] * (self.width * self.width)
		## 隣のマスへの 8 方向の添字の差。
		self.directions = (-self.width - 1, -self.width, -self.width + 1, -1, 1,
			self.width - 1, self.width, self.width + 1)
		## あと調べられるマスの数。
		self.budget = max(0, budget)
		## 予算を使い切ったか。
		self.exhausted = False
		## (添字, マスの評価, 近くの角の添字) の一覧。評価の高い順。角の隣でないマスは、角の添字が 0。
		self.squares = []
		# 角を重くし、角が空いている間は隣のマスを避ける。
		for index, stone in enumerate(board):
			y, x = divmod(index, size)
			at = (y + 1) * self.width + x + 1
			self.board[at] = stone
			distance_y = min(y, size - 1 - y)
			distance_x = min(x, size - 1 - x)
			near, far = min(distance_y, distance_x), max(distance_y, distance_x)
			corner = 0
			if far == 0:
				value = 100
			elif far == 1:
				value = -50 if near == 1 else -25
				corner_y = size - 1 if y > distance_y else 0
				corner_x = size - 1 if x > distance_x else 0
				corner = (corner_y + 1) * self.width + corner_x + 1
			elif near == 0:
				value = 8
			elif near == 1:
				value = -2
			else:
				value = 1
			self.squares.append((at, value, corner))
		self.squares.sort(key=lambda square: -square[1])
		## 実際の縦横のマス数。
		self.size = size

	############################################################################
	#	@brief			石を置いて相手の石を裏返す。1 つも裏返せないときは盤面を変えない
	#	@fn			_play(self, at, color)
	#	@param[in]		self
	#	@param[in]		at	置くマスの添字
	#	@param[in]		color	置く色
	#	@return			裏返したマスの添字の一覧
	#
	############################################################################
	def _play(self, at, color):
		flipped = []
		other = 3 - color
		for direction in self.directions:
			index = at + direction
			if self.board[index] != other:
				continue
			while self.board[index] == other:
				index += direction
			if self.board[index] != color:
				continue
			index -= direction
			while index != at:
				flipped.append(index)
				index -= direction
		if flipped:
			for index in flipped:
				self.board[index] = color
			self.board[at] = color
		return flipped

	############################################################################
	#	@brief			_play で置いた石を取り、裏返した石を戻す
	#	@fn			_undo(self, at, color, flipped)
	#	@param[in]		self
	#	@param[in]		at	置いたマスの添字
	#	@param[in]		color	置いた色
	#	@param[in]		flipped	_play が返した一覧
	#	@return			ありません
	#
	############################################################################
	def _undo(self, at, color, flipped):
		for index in flipped:
			self.board[index] = 3 - color
		self.board[at] = 0

	############################################################################
	#	@brief			1 局面ぶんの予算を使う。足りなくなったら exhausted を立てる
	#	@fn			_spend(self)
	#	@param[in]		self
	#	@return			ありません
	#
	############################################################################
	def _spend(self):
		# 時間ではなく調べたマス数を数え、機種差を抑える。
		self.budget -= len(self.squares)
		if self.budget < 0:
			self.exhausted = True

	############################################################################
	#	@brief			石の数の差を返す
	#	@fn			_stone_difference(self, color)
	#	@param[in]		self
	#	@param[in]		color	数える側の色
	#	@return			color の石の数から相手の石の数を引いた値
	#
	############################################################################
	def _stone_difference(self, color):
		return self.board.count(color) - self.board.count(3 - color)

	############################################################################
	#	@brief			いまの局面を、マスの評価と置けるマスの数で評価する。両者とも置けなければ石の差で評価する
	#	@fn			_estimate(self, color)
	#	@param[in]		self
	#	@param[in]		color	評価する側の色
	#	@return			評価値。大きいほど color に有利
	#
	############################################################################
	def _estimate(self, color):
		self._spend()
		value = own_moves = other_moves = 0
		other = 3 - color
		board = self.board
		directions = self.directions
		for at, square_value, corner in self.squares:
			stone = board[at]
			if stone:
				if corner and board[corner]:
					square_value = 8
				value += square_value if stone == color else -square_value
				continue
			can_play = can_reply = False
			for direction in directions:
				index = at + direction
				first = board[index]
				if first == other and not can_play:
					while board[index] == other:
						index += direction
					if board[index] == color:
						can_play = True
				elif first == color and not can_reply:
					while board[index] == color:
						index += direction
					if board[index] == other:
						can_reply = True
				if can_play and can_reply:
					break
			own_moves += can_play
			other_moves += can_reply
		if not own_moves and not other_moves:
			return self._stone_difference(color) * _STONE_VALUE
		return value + 6 * (own_moves - other_moves)

	############################################################################
	#	@brief			1 つの方向に、挟んで裏返せる石があるかを返す
	#	@fn			_playable_direction(self, at, color, direction)
	#	@param[in]		self
	#	@param[in]		at	置くマスの添字
	#	@param[in]		color	置く色
	#	@param[in]		direction	調べる方向の添字の差
	#	@return			あれば True
	#
	############################################################################
	def _playable_direction(self, at, color, direction):
		index = at + direction
		if self.board[index] != 3 - color:
			return False
		while self.board[index] == 3 - color:
			index += direction
		return self.board[index] == color

	############################################################################
	#	@brief			αβ法で先読みして、局面を評価する
	#	@fn			_search(self, color, depth, alpha, beta)
	#	@param[in]		self
	#	@param[in]		color	次に打つ色
	#	@param[in]		depth	先読みする残りの手数
	#	@param[in]		alpha	すでに確保できている評価値
	#	@param[in]		beta	相手が許す評価値の上限。これ以上なら打ち切る
	#	@return			color から見た評価値。予算を使い切ったときは 0
	#
	############################################################################
	def _search(self, color, depth, alpha, beta):
		# αβ法で先読みし、予算切れなら完了済みの深さを使う。
		if depth == 0:
			return self._estimate(color)
		self._spend()
		if self.exhausted:
			return 0
		best = -_INFINITY
		moved = False
		for at, _, _ in self.squares:
			if self.board[at]:
				continue
			flipped = self._play(at, color)
			if not flipped:
				continue
			moved = True
			value = -self._search(3 - color, depth - 1, -beta, -alpha)
			self._undo(at, color, flipped)
			if self.exhausted:
				return 0
			best = max(best, value)
			alpha = max(alpha, best)
			if alpha >= beta:
				break
		if moved:
			return best
		if any(not self.board[at] and self._playable(at, 3 - color)
				for at, _, _ in self.squares):
			return -self._search(3 - color, depth, -beta, -alpha)
		return self._stone_difference(color) * _STONE_VALUE

	############################################################################
	#	@brief			そのマスに置けるかを返す。マスが空いているかは調べない
	#	@fn			_playable(self, at, color)
	#	@param[in]		self
	#	@param[in]		at	置くマスの添字
	#	@param[in]		color	置く色
	#	@return			置けるなら True
	#
	############################################################################
	def _playable(self, at, color):
		return any(self._playable_direction(at, color, direction) for direction in self.directions)

	def best(self, color):
		# 同じ評価の手をすべて残し、着手時に無作為に選ぶ。
		"""探索で評価が同じ最善手を返す。予算が尽きても合法手を保つ。"""
		moves = [(at, (at // self.width - 1, at % self.width - 1))
			for at, _, _ in self.squares if self.board[at] == 0 and self._playable(at, color)]
		if not moves:
			return []
		best_moves = [moves[0][1]]
		order = moves[:]
		empty = sum(self.board[at] == 0 for at, _, _ in self.squares)
		for depth in range(empty):
			current_best = -_INFINITY
			equal = []
			for at, point in order:
				flipped = self._play(at, color)
				value = -self._search(3 - color, depth, -_INFINITY, -(current_best - 1))
				self._undo(at, color, flipped)
				if self.exhausted and depth > 0:
					return best_moves
				if value > current_best:
					current_best, equal = value, []
				if value == current_best:
					equal.append((at, point))
			best_moves = [point for _, point in equal]
			order = equal + [move for move in order if move not in equal]
			if self.exhausted:
				break
		return best_moves


def level_budget(level, size, budget=_SEARCH_BUDGET):
	"""やや強いは盤面規模に応じて予算を抑える。"""
	if level == 3:
		return min(budget, _FAIR_BUDGET_PER_SQUARE * size * size)
	return budget


def cpu_budget(move):
	"""連続して CPU が打つ場合は、一手ごとに予算を半減する。"""
	return _SEARCH_BUDGET >> min(move, 62)
