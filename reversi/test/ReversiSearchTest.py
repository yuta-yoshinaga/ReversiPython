import random

from model import ReversiSearch


def legal_moves(board, size, color):
	moves = []
	for y in range(size):
		for x in range(size):
			if board[y * size + x]:
				continue
			for dy in (-1, 0, 1):
				for dx in (-1, 0, 1):
					if not (dy or dx):
						continue
					yy, xx = y + dy, x + dx
					seen = False
					while 0 <= yy < size and 0 <= xx < size and board[yy * size + xx] == 3 - color:
						seen = True
						yy += dy
						xx += dx
					if seen and 0 <= yy < size and 0 <= xx < size and board[yy * size + xx] == color:
						moves.append((y, x))
						break
	return moves


def place(board, size, color, move):
	y, x = move
	changed = board[:]
	changed[y * size + x] = color
	for dy in (-1, 0, 1):
		for dx in (-1, 0, 1):
			if not (dy or dx):
				continue
			yy, xx = y + dy, x + dx
			line = []
			while 0 <= yy < size and 0 <= xx < size and changed[yy * size + xx] == 3 - color:
				line.append(yy * size + xx)
				yy += dy
				xx += dx
			if line and 0 <= yy < size and 0 <= xx < size and changed[yy * size + xx] == color:
				for index in line:
					changed[index] = color
	return changed


def exact_value(board, size, color):
	moves = legal_moves(board, size, color)
	if not moves:
		other = legal_moves(board, size, 3 - color)
		if not other:
			return board.count(color) - board.count(3 - color)
		return -exact_value(board, size, 3 - color)
	return max(-exact_value(place(board, size, color, move), size, 3 - color) for move in moves)


def late_board(seed):
	rng = random.Random(seed)
	size = 6
	board = [0] * (size * size)
	board[2 * size + 2] = board[3 * size + 3] = 1
	board[2 * size + 3] = board[3 * size + 2] = 2
	color = 1
	while board.count(0) > 6:
		moves = legal_moves(board, size, color)
		if moves:
			board = place(board, size, color, rng.choice(moves))
		color = 3 - color
	return board, color


def test_case1():
	# 合法手だけを返し、盤を変えず、予算を守る
	board = [0] * 36
	board[2 * 6 + 2] = board[3 * 6 + 3] = 1
	board[2 * 6 + 3] = board[3 * 6 + 2] = 2
	before = board[:]
	search = ReversiSearch.ReversiSearch(board, 6, 0)
	moves = search.best(1)
	assert moves and all(move in legal_moves(board, 6, 1) for move in moves)
	assert board == before
	assert search.best(1) == moves
	assert ReversiSearch.level_budget(3, 6, 100_000) == 3_600
	assert ReversiSearch.level_budget(3, 20, 100_000) == 40_000
	assert ReversiSearch.cpu_budget(1) == ReversiSearch.cpu_budget(0) // 2


def test_case2():
	# 角を取る
	corner_board = [0] * 36
	corner_board[1] = 2
	corner_board[2] = 1
	corner_moves = ReversiSearch.ReversiSearch(corner_board, 6, 0).best(1)
	assert (0, 0) in corner_moves


def test_case3():
	# 角を渡す手を避ける
	trap_board = [0] * 36
	trap_board[2], trap_board[3] = 2, 1
	trap_board[3 * 6 + 3], trap_board[2 * 6 + 2] = 2, 1
	assert (0, 1) not in ReversiSearch.ReversiSearch(trap_board, 6, 100_000).best(1)


def test_case4():
	# 打てる場所がなければ空
	pass_board, pass_color = late_board(71)
	assert not legal_moves(pass_board, 6, pass_color)
	pass_search = ReversiSearch.ReversiSearch(pass_board, 6, 100_000)
	assert pass_search.best(pass_color) == []
	assert not pass_search.exhausted


def test_case5():
	# 終盤は総当たりと同じ最善手
	for seed in (4, 29, 70):
		late, color = late_board(seed)
		legal = legal_moves(late, 6, color)
		best = ReversiSearch.ReversiSearch(late, 6, 100_000).best(color)
		if legal:
			values = {move: -exact_value(place(late, 6, color, move), 6, 3 - color)
				for move in legal}
			assert best and all(values[move] == max(values.values()) for move in best)
		else:
			assert best == []


def test_case6():
	# どの盤の大きさでも打てる
	for size in (6, 7, 16, 20):
		board_size = size * size
		board = [0] * board_size
		low, high = size // 2 - 1, size // 2
		board[low * size + low] = board[high * size + high] = 1
		board[low * size + high] = board[high * size + low] = 2
		moves = ReversiSearch.ReversiSearch(board, size, 0).best(1)
		assert moves and all(move in legal_moves(board, size, 1) for move in moves)


if __name__ == '__main__':
	cases = [test_case1, test_case2, test_case3, test_case4, test_case5, test_case6]
	for number, case in enumerate(cases, 1):
		try:
			case()
			print('TEST CASE' + str(number) + ' OK')
		except AssertionError as error:
			print('TEST CASE' + str(number) + ' NG ' + str(error))
