"""
局域网五子棋 - Flask Web 服务器
B/S 架构，浏览器直接访问
支持观战模式
"""
from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, emit, join_room
import json
import uuid
from game import GomokuGame, BOARD_SIZE, BLACK, WHITE, EMPTY

# 配置
app = Flask(__name__)
app.config['SECRET_KEY'] = 'gomoku-secret-key'
socketio = SocketIO(app, cors_allowed_origions="*", ping_timeout=30, ping_interval=10)

# 游戏房间存储
rooms = {}

# HTML 模板
HTML_TEMPLATE = r'''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Gomoku LAN</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: "Microsoft YaHei", Arial, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            color: #eee;
        }
        h1 { margin: 20px 0; font-size: 2.5em; }
        .container {
            display: flex;
            gap: 20px;
            padding: 20px;
            flex-wrap: wrap;
            justify-content: center;
            max-width: 900px;
        }
        .panel {
            background: rgba(255,255,255,0.1);
            border-radius: 15px;
            padding: 20px;
            backdrop-filter: blur(10px);
        }
        #connect-panel { text-align: center; min-width: 350px; }
        #game-panel { display: none; }
        .name-input {
            padding: 12px 20px; margin: 10px;
            border: none; border-radius: 25px;
            background: rgba(255,255,255,0.2);
            color: #fff; font-size: 16px; width: 250px; outline: none;
        }
        .name-input::placeholder { color: rgba(255,255,255,0.6); }
        .name-input:focus { background: rgba(255,255,255,0.3); }
        button {
            padding: 12px 30px; margin: 10px;
            border: none; border-radius: 25px;
            background: linear-gradient(135deg, #00b09b, #96c93d);
            color: #fff; font-size: 16px;
            cursor: pointer; transition: transform 0.2s;
        }
        button:hover { transform: translateY(-2px); }
        button:disabled { background: #666; cursor: not-allowed; }
        .btn-create { background: linear-gradient(135deg, #f39c12, #e67e22); }
        .btn-watch { background: linear-gradient(135deg, #9b59b6, #8e44ad); }
        .btn-red { background: linear-gradient(135deg, #eb3349, #f45c43); }
        #status { margin: 15px 0; font-size: 1.2em; color: #ffd700; }
        .room-list {
            display: flex; flex-direction: column; gap: 10px;
            margin-top: 20px; max-height: 350px; overflow-y: auto; width: 100%;
        }
        .room-card {
            background: rgba(255,255,255,0.15); border-radius: 10px;
            padding: 15px 20px; display: flex; justify-content: space-between;
            align-items: center; cursor: pointer; transition: all 0.2s;
            border: 2px solid transparent;
        }
        .room-card:hover { background: rgba(255,255,255,0.25); transform: scale(1.02); }
        .room-card.waiting { border-left: 4px solid #f39c12; }
        .room-card.playing { border-left: 4px solid #2ecc71; }
        .room-card.full { border-left: 4px solid #2ecc71; }
        .room-info { text-align: left; }
        .room-name { font-size: 1.1em; font-weight: bold; }
        .room-host { font-size: 0.85em; color: #aaa; }
        .room-players { font-size: 0.8em; color: #888; }
        .room-btns { display: flex; gap: 8px; }
        .room-btn { padding: 6px 15px; font-size: 0.85em; border-radius: 15px; }
        .room-status { font-size: 0.9em; padding: 5px 12px; border-radius: 15px; }
        .room-status.waiting { background: #f39c12; color: #fff; }
        .room-status.playing { background: #2ecc71; color: #fff; }
        .empty-msg { color: #888; font-style: italic; padding: 20px; }
        #board { background: linear-gradient(145deg, #d4a76a, #c9955c); border-radius: 10px; padding: 15px; }
        #board canvas { display: block; cursor: pointer; }
        #board canvas.no-click { cursor: default; }
        .player-info { margin: 15px 0; padding: 15px; background: rgba(0,0,0,0.2); border-radius: 10px; }
        .player-info .name { font-size: 1.2em; font-weight: bold; }
        .player-info .color { font-size: 0.9em; opacity: 0.8; }
        .spectator-badge { background: #9b59b6; padding: 3px 10px; border-radius: 10px; font-size: 0.8em; }
        .watchers-info { margin-top: 10px; font-size: 0.85em; color: #aaa; }
        .waiting-text { color: #f39c12; font-style: italic; }
        .ready-text { color: #2ecc71; }
        .turn-text { color: #e74c3c; font-weight: bold; animation: pulse 1s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
        #result-modal {
            display: none; position: fixed; top: 0; left: 0;
            width: 100%; height: 100%; background: rgba(0,0,0,0.8);
            justify-content: center; align-items: center; z-index: 1000;
        }
        #result-modal.show { display: flex; }
        .modal-content {
            background: linear-gradient(135deg, #1a1a2e, #16213e);
            padding: 40px; border-radius: 20px; text-align: center;
        }
        .modal-content h2 { font-size: 2.5em; margin-bottom: 20px; }
        .modal-content p { font-size: 1.3em; margin-bottom: 30px; }
        .room-info-fixed { position: fixed; top: 10px; right: 10px; background: rgba(0,0,0,0.5); padding: 10px 20px; border-radius: 20px; font-size: 0.9em; }
    </style>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
</head>
<body>
    <h1>Gomoku</h1>
    <div class="room-info-fixed" id="room-info"></div>
    <div class="container">
        <div class="panel" id="connect-panel">
            <input type="text" id="player-name" class="name-input" placeholder="Your name" maxlength="10">
            <br>
            <button class="btn-create" onclick="createRoom()">Create Room</button>
            <div id="status"></div>
            <h3 style="margin: 20px 0 10px;">Rooms</h3>
            <div class="room-list" id="room-list">
                <div class="empty-msg">No rooms. Create one!</div>
            </div>
        </div>
        <div class="panel" id="game-panel">
            <div class="player-info" id="my-info">
                <div class="name" id="my-name">-</div>
                <div class="color" id="my-color">-</div>
            </div>
            <div id="board"><canvas id="canvas" width="620" height="620"></canvas></div>
            <div class="player-info" id="opponent-info">
                <div class="name">Waiting for opponent...</div>
                <div class="color waiting-text" id="opponent-status"></div>
            </div>
            <div class="watchers-info" id="watchers-info"></div>
            <button class="btn-red" onclick="leaveGame()" style="margin-top:15px">Exit</button>
        </div>
    </div>
    <div id="result-modal">
        <div class="modal-content">
            <h2 id="result-title">Game Over</h2>
            <p id="result-message"></p>
            <button onclick="restartGame()">Play Again</button>
            <button class="btn-red" onclick="leaveGame()">Exit</button>
        </div>
    </div>
    <script>
        const CELL_SIZE = 40, BOARD_SIZE = 15, OFFSET = 20;
        let socket = null, myPlayerId = null, myColor = null, currentPlayer = null, gameOver = false, isSpectator = false, board = [], roomCode = '', rooms = [];
        const canvas = document.getElementById('canvas'), ctx = canvas.getContext('2d');

        function initBoard() { board = []; for (let i = 0; i < BOARD_SIZE; i++) board.push(new Array(BOARD_SIZE).fill(0)); drawBoard(); }
        function drawBoard() {
            ctx.fillStyle = '#d4a76a'; ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.strokeStyle = '#5a4020'; ctx.lineWidth = 1;
            for (let i = 0; i < BOARD_SIZE; i++) {
                ctx.beginPath(); ctx.moveTo(OFFSET + i * CELL_SIZE, OFFSET);
                ctx.lineTo(OFFSET + i * CELL_SIZE, OFFSET + (BOARD_SIZE - 1) * CELL_SIZE); ctx.stroke();
                ctx.beginPath(); ctx.moveTo(OFFSET, OFFSET + i * CELL_SIZE);
                ctx.lineTo(OFFSET + (BOARD_SIZE - 1) * CELL_SIZE, OFFSET + i * CELL_SIZE); ctx.stroke();
            }
            [[3,3],[3,11],[11,3],[11,11],[7,7]].forEach(([x,y]) => { ctx.beginPath(); ctx.arc(OFFSET+x*CELL_SIZE, OFFSET+y*CELL_SIZE, 4, 0, Math.PI*2); ctx.fillStyle='#5a4020'; ctx.fill(); });
        }
        function drawPiece(x, y, color) {
            const cx = OFFSET + x * CELL_SIZE, cy = OFFSET + y * CELL_SIZE, r = 16;
            ctx.beginPath(); ctx.arc(cx+2, cy+2, r, 0, Math.PI*2); ctx.fillStyle='rgba(0,0,0,0.3)'; ctx.fill();
            if (color === 1) { const g = ctx.createRadialGradient(cx-4, cy-4, 2, cx, cy, r); g.addColorStop(0,'#444'); g.addColorStop(1,'#111'); ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI*2); ctx.fillStyle=g; ctx.fill(); }
            else { const g = ctx.createRadialGradient(cx-4, cy-4, 2, cx, cy, r); g.addColorStop(0,'#fff'); g.addColorStop(1,'#ddd'); ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI*2); ctx.fillStyle=g; ctx.fill(); ctx.strokeStyle='#ccc'; ctx.lineWidth=1; ctx.stroke(); }
            ctx.beginPath(); ctx.arc(cx, cy, 4, 0, Math.PI*2); ctx.fillStyle='#e74c3c'; ctx.fill();
        }

        canvas.addEventListener('click', (e) => {
            if (gameOver || isSpectator || currentPlayer !== myColor) return;
            const rect = canvas.getBoundingClientRect(), x = Math.round((e.clientX-rect.left-OFFSET)/CELL_SIZE), y = Math.round((e.clientY-rect.top-OFFSET)/CELL_SIZE);
            if (x >= 0 && x < BOARD_SIZE && y >= 0 && y < BOARD_SIZE && board[y][x] === 0) socket.emit('move', {x, y, room: roomCode});
        });

        function connectSocket() {
            socket = io();
            socket.on('connect', () => socket.emit('get_rooms'));
            socket.on('rooms_update', (list) => { rooms = list; renderRoomList(); });
            socket.on('joined', (data) => {
                isSpectator = data.is_spectator || false;
                myPlayerId = data.player_id; myColor = data.color; roomCode = data.room;
                let title = isSpectator ? 'Spectating - ' : 'Room: ';
                document.getElementById('room-info').textContent = title + roomCode;
                if (isSpectator) {
                    document.getElementById('my-name').innerHTML = (data.name || 'Spectator') + ' <span class="spectator-badge">Watching</span>';
                    document.getElementById('my-color').textContent = 'Observing the game';
                } else {
                    document.getElementById('my-name').textContent = data.name || 'Player ' + myPlayerId;
                    document.getElementById('my-color').textContent = myColor === 1 ? 'Black' : 'White';
                }
                showGamePanel(); initBoard();
                if (isSpectator) {
                    canvas.classList.add('no-click');
                    updateStatus('Watching...');
                } else {
                    updateStatus('Waiting for opponent...');
                }
            });
            socket.on('player_joined', (data) => {
                document.querySelector('#opponent-info .name').textContent = data.name || 'Player ' + data.player_id;
                document.querySelector('#opponent-info .color').textContent = 'Ready!';
                document.querySelector('#opponent-info .color').className = 'color ready-text';
            });
            socket.on('player_left', (data) => {
                if (!data.is_spectator) {
                    document.querySelector('#opponent-info .name').textContent = 'Opponent left';
                    gameOver = true;
                }
            });
            socket.on('spectator_joined', (data) => {
                document.getElementById('watchers-info').textContent = 'Watchers: ' + data.count;
            });
            socket.on('spectator_left', (data) => {
                document.getElementById('watchers-info').textContent = data.count > 0 ? 'Watchers: ' + data.count : '';
            });
            socket.on('game_start', (data) => { currentPlayer = data.current_player; updateStatus(); });
            socket.on('move', (data) => { board[data.y][data.x] = data.player; currentPlayer = data.current_player; drawPiece(data.x, data.y, data.player); updateStatus(); });
            socket.on('sync_board', (data) => {
                board = data.board; currentPlayer = data.current_player;
                for (let y = 0; y < BOARD_SIZE; y++) {
                    for (let x = 0; x < BOARD_SIZE; x++) {
                        if (board[y][x] !== 0) drawPiece(x, y, board[y][x]);
                    }
                }
                if (!isSpectator) updateStatus();
            });
            socket.on('game_over', (data) => { gameOver = true; showResult(data.result, data.winner); });
            socket.on('room_full', () => { alert('Room is full'); showConnectPanel(); });
            socket.on('restart', () => { gameOver = false; currentPlayer = 1; initBoard(); document.getElementById('result-modal').classList.remove('show'); updateStatus(); });
        }

        function renderRoomList() {
            const list = document.getElementById('room-list');
            if (rooms.length === 0) { list.innerHTML = '<div class="empty-msg">No rooms. Create one!</div>'; return; }
            list.innerHTML = rooms.map(room => {
                let statusClass = room.players >= 2 ? 'playing' : 'waiting';
                let statusText = room.players >= 2 ? 'Playing' : 'Waiting';
                let btns = '';
                if (room.players < 2) {
                    btns = `<button class="room-btn" onclick="event.stopPropagation();joinRoom('${room.code}')">Join</button>`;
                } else {
                    btns = `<button class="room-btn btn-watch" onclick="event.stopPropagation();watchRoom('${room.code}')">Watch</button>`;
                }
                return `<div class="room-card ${statusClass}" onclick="room.players < 2 ? joinRoom('${room.code}') : watchRoom('${room.code}')">
                    <div class="room-info"><div class="room-name">${room.code}</div><div class="room-host">Host: ${room.host}</div><div class="room-players">Players: ${room.players}/2 | Spectators: ${room.spectators || 0}</div></div>
                    <div class="room-btns">${btns}<div class="room-status ${statusClass}">${statusText}</div></div></div>`;
            }).join('');
        }

        function createRoom() {
            const name = document.getElementById('player-name').value.trim() || 'Player';
            if (!socket) { connectSocket(); socket.on('connect', () => socket.emit('create_room', {name})); }
            else socket.emit('create_room', {name});
            document.getElementById('status').textContent = 'Creating room...';
        }

        function joinRoom(code) { const name = document.getElementById('player-name').value.trim() || 'Player'; socket.emit('join', {name, room: code}); document.getElementById('status').textContent = 'Joining...'; }
        function watchRoom(code) { const name = document.getElementById('player-name').value.trim() || 'Spectator'; socket.emit('watch', {name, room: code}); document.getElementById('status').textContent = 'Watching...'; }

        function updateStatus(customMsg) {
            if (isSpectator) return;
            if (customMsg) { document.getElementById('my-info').querySelector('.color').textContent = customMsg; return; }
            if (currentPlayer === myColor) { document.getElementById('my-info').querySelector('.color').textContent = 'Your turn!'; document.getElementById('my-info').querySelector('.color').className='color turn-text'; }
            else { document.getElementById('my-info').querySelector('.color').textContent = 'Waiting...'; document.getElementById('my-info').querySelector('.color').className='color waiting-text'; }
        }

        function showResult(result, winner) {
            const m = document.getElementById('result-modal'), t = document.getElementById('result-title'), msg = document.getElementById('result-message');
            if (result === 'win') { t.textContent = isSpectator ? (winner === 1 ? 'Black Wins!' : 'White Wins!') : (winner === myPlayerId ? 'You Win!' : 'You Lost'); t.style.color = '#2ecc71'; }
            else { t.textContent = 'Draw!'; t.style.color = '#f39c12'; msg.textContent = 'Board is full'; }
            m.classList.add('show');
        }

        function restartGame() { socket.emit('restart', {room: roomCode}); }
        function leaveGame() { if (socket) { socket.emit('leave', {room: roomCode}); socket.disconnect(); socket = null; } showConnectPanel(); }
        function showConnectPanel() { document.getElementById('connect-panel').style.display = 'block'; document.getElementById('game-panel').style.display = 'none'; document.getElementById('room-info').textContent = ''; document.getElementById('status').textContent = ''; roomCode = ''; isSpectator = false; canvas.classList.remove('no-click'); }
        function showGamePanel() { document.getElementById('connect-panel').style.display = 'none'; document.getElementById('game-panel').style.display = 'block'; document.getElementById('result-modal').classList.remove('show'); document.getElementById('watchers-info').textContent = ''; }
        connectSocket();
    </script>
</body>
</html>
'''


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@socketio.on('get_rooms')
def handle_get_rooms():
    """获取房间列表"""
    room_list = []
    for code, room in rooms.items():
        host_name = list(room['names'].values())[0] if room['names'] else 'Unknown'
        spectators = len(room.get('spectators', {}))
        room_list.append({
            'code': code,
            'host': host_name,
            'players': len(room['players']),
            'spectators': spectators
        })
    emit('rooms_update', room_list)


@socketio.on('create_room')
def handle_create_room(data):
    """创建房间"""
    name = data.get('name', 'Player')
    room_code = str(uuid.uuid4())[:8].upper()

    rooms[room_code] = {
        'game': GomokuGame(),
        'players': {},
        'names': {},
        'spectators': {}
    }

    player_id = 1
    rooms[room_code]['players'][request.sid] = player_id
    rooms[room_code]['names'][request.sid] = name
    join_room(room_code)

    emit('joined', {
        'player_id': player_id,
        'color': BLACK,
        'room': room_code,
        'name': name,
        'is_spectator': False
    })

    handle_get_rooms()


@socketio.on('join')
def handle_join(data):
    """处理玩家加入"""
    name = data.get('name', 'Player')
    room_code = data.get('room')

    if not room_code or room_code not in rooms:
        emit('error', {'message': 'Room not found'})
        return

    room = rooms[room_code]

    if len(room['players']) >= 2:
        emit('room_full')
        return

    player_id = len(room['players']) + 1
    room['players'][request.sid] = player_id
    room['names'][request.sid] = name
    join_room(room_code)

    color = BLACK if player_id == 1 else WHITE
    emit('joined', {
        'player_id': player_id,
        'color': color,
        'room': room_code,
        'name': name,
        'is_spectator': False
    })

    emit('player_joined', {
        'player_id': player_id,
        'name': name,
        'is_spectator': False
    }, room=room_code, include_self=False)

    # 如果两人都在，开始游戏
    if len(room['players']) == 2:
        room['game'] = GomokuGame()
        emit('game_start', {'current_player': BLACK}, room=room_code)

    handle_get_rooms()


@socketio.on('watch')
def handle_watch(data):
    """处理观众加入"""
    name = data.get('name', 'Spectator')
    room_code = data.get('room')

    if not room_code or room_code not in rooms:
        emit('error', {'message': 'Room not found'})
        return

    room = rooms[room_code]

    if 'spectators' not in room:
        room['spectators'] = {}

    room['spectators'][request.sid] = name
    join_room(room_code)

    # 同步当前棋盘状态
    game = room['game']
    emit('joined', {
        'player_id': None,
        'color': None,
        'room': room_code,
        'name': name,
        'is_spectator': True
    })

    # 同步棋盘
    if game.moves_count > 0:
        emit('sync_board', {
            'board': game.get_board(),
            'current_player': game.current_player
        })

    # 通知其他观众
    emit('spectator_joined', {
        'count': len(room['spectators'])
    }, room=room_code, include_self=False)

    handle_get_rooms()


@socketio.on('move')
def handle_move(data):
    room_code = data.get('room')
    x, y = data.get('x'), data.get('y')

    if room_code not in rooms:
        return

    room = rooms[room_code]
    game = room['game']
    player_id = room['players'].get(request.sid)

    if not player_id or game.game_over:
        return

    expected = BLACK if player_id == 1 else WHITE
    if game.current_player != expected:
        return

    if not game.is_valid_move(x, y):
        return

    game.make_move(x, y)

    emit('move', {'x': x, 'y': y, 'player': player_id, 'current_player': game.current_player}, room=room_code)

    if game.game_over:
        if game.winner is None:
            emit('game_over', {'result': 'draw'}, room=room_code)
        else:
            for sid, pid in room['players'].items():
                emit('game_over', {'result': 'win' if pid == game.winner else 'lose', 'winner': pid}, room=sid)


@socketio.on('restart')
def handle_restart(data):
    room_code = data.get('room')
    if room_code in rooms:
        rooms[room_code]['game'] = GomokuGame()
        emit('restart', room=room_code)


@socketio.on('leave')
def handle_leave(data):
    room_code = data.get('room')
    if room_code in rooms:
        room = rooms[room_code]

        # 检查是玩家还是观众
        if request.sid in room['players']:
            player_id = room['players'].pop(request.sid, None)
            room['names'].pop(request.sid, None)
            if player_id:
                emit('player_left', {'is_spectator': False}, room=room_code, include_self=False)
            if not room['players']:
                del rooms[room_code]
            else:
                room['game'] = GomokuGame()
        elif 'spectators' in room and request.sid in room['spectators']:
            room['spectators'].pop(request.sid, None)
            emit('spectator_left', {'is_spectator': True, 'count': len(room.get('spectators', {}))}, room=room_code, include_self=False)

        handle_get_rooms()


@socketio.on('disconnect')
def handle_disconnect():
    for room_code, room in list(rooms.items()):
        if request.sid in room['players']:
            player_id = room['players'].pop(request.sid, None)
            room['names'].pop(request.sid, None)
            emit('player_left', {'is_spectator': False}, room=room_code, include_self=False)
            if not room['players']:
                del rooms[room_code]
            else:
                room['game'] = GomokuGame()
            break
        elif 'spectators' in room and request.sid in room['spectators']:
            room['spectators'].pop(request.sid, None)
            emit('spectator_left', {'is_spectator': True, 'count': len(room.get('spectators', {}))}, room=room_code, include_self=False)
            break
    handle_get_rooms()


if __name__ == '__main__':
    import socket as socket_module

    def get_local_ip():
        try:
            s = socket_module.socket(socket_module.AF_INET, socket_module.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"

    port = 8765
    local_ip = get_local_ip()

    print("=" * 50)
    print("  Gomoku LAN Server")
    print("=" * 50)
    print(f"  Local:    http://localhost:{port}")
    print(f"  Network:  http://{local_ip}:{port}")
    print("=" * 50)
    print("  Share the URL with your friends!")
    print("=" * 50)

    socketio.run(app, host='0.0.0.0', port=port, debug=False)
