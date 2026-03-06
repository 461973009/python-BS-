"""
游戏核心逻辑 - 五子棋
15x15 棋盘，判断胜负
"""

# 棋盘常量
BOARD_SIZE = 15
EMPTY = 0
BLACK = 1
WHITE = 2


class GomokuGame:
    """五子棋游戏核心类"""

    def __init__(self):
        self.board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.current_player = BLACK
        self.moves_count = 0
        self.winner = None
        self.game_over = False

    def reset(self):
        """重置游戏"""
        self.board = [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)]
        self.current_player = BLACK
        self.moves_count = 0
        self.winner = None
        self.game_over = False

    def is_valid_move(self, x: int, y: int) -> bool:
        """检查落子是否有效"""
        if x < 0 or x >= BOARD_SIZE or y < 0 or y >= BOARD_SIZE:
            return False
        return self.board[y][x] == EMPTY

    def make_move(self, x: int, y: int) -> bool:
        """执行落子"""
        if not self.is_valid_move(x, y):
            return False

        self.board[y][x] = self.current_player
        self.moves_count += 1

        # 检查是否获胜
        if self.check_win(x, y):
            self.winner = self.current_player
            self.game_over = True
            return True

        # 检查是否平局
        if self.moves_count >= BOARD_SIZE * BOARD_SIZE:
            self.game_over = True
            return True

        # 切换玩家
        self.current_player = BLACK if self.current_player == WHITE else WHITE
        return True

    def check_win(self, x: int, y: int) -> bool:
        """检查是否五子连珠"""
        color = self.board[y][x]
        directions = [
            (1, 0),   # 水平
            (0, 1),   # 垂直
            (1, 1),   # 对角线 \
            (1, -1),  # 反对角线 /
        ]

        for dx, dy in directions:
            count = 1

            # 正方向
            nx, ny = x + dx, y + dy
            while 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and self.board[ny][nx] == color:
                count += 1
                nx += dx
                ny += dy

            # 反方向
            nx, ny = x - dx, y - dy
            while 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and self.board[ny][nx] == color:
                count += 1
                nx -= dx
                ny -= dy

            if count >= 5:
                return True

        return False

    def get_board(self):
        """获取棋盘副本"""
        return [row[:] for row in self.board]

    def is_full(self) -> bool:
        """检查棋盘是否已满"""
        return self.moves_count >= BOARD_SIZE * BOARD_SIZE
