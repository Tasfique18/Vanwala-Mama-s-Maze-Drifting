from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time

W_WIDTH = 1000
W_HEIGHT = 800
fovY = 45

state = {
    'pos_x': 120,
    'pos_y': 120,
    'velocity': 0,
    'yaw': 90,
    'cam_yaw_offset': 0,
    'cam_pitch_offset': 0,
    'steer_angle': 0,
    'wheel_rot': 0,
    'cam_mode': 0,
    'shield': False,
    'compass': False,
    'items_collected': 0, 
    'l1_total_fruits': 5,
    'accelerating': False,
    'braking': False,
    'turning_left': False,
    'turning_right': False,
    'boost': False,
    'level': 1,
    'l1_items_total': 0,       
    'coins_collected_lvl2': 0,
    'total_coins_lvl2': 0,
    'time_remaining': 180,
    'last_time_update': 0,     
    'game_over': False,
    'cam_yaw_rotate': 0,
    'cheat_mode_unlocked': False,
    'cheat_active': False,
    'l2_timer_expired': False,
    'victory': False,
    'life': 100.0,
    'clash_count': 0,
    'last_clash_time': 0,
    'shield_bumps': 0,
    'cam_locked': False,
    'cam_lock_x': 0,
    'cam_lock_y': 0,
    'cam_lock_z': 0
}

# Tile IDs: 0=Road, 1=Wall, 2=Manhole, 3-7=Vegetables, 8=Compass, 9=Shield, 10=Exit(L1), 11=Coin, 12=Time, 13=Door(L2), 14=Exit(L3)
TILE_SIZE = 80

# Generate maze using DFS algorithm for Level 1
def generate_maze_dfs(rows, cols):
    if rows % 2 == 0: rows += 1
    if cols % 2 == 0: cols += 1
    maze = [[1 for _ in range(cols)] for _ in range(rows)]
    start_r, start_c = 1, 1
    maze[start_r][start_c] = 0
    stack = [(start_r, start_c)]
    visited = set()
    visited.add((start_r, start_c))
    while stack:
        current_r, current_c = stack[-1]
        neighbors = []
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        for dr, dc in directions:
            nr, nc = current_r + dr, current_c + dc
            if 1 <= nr < rows - 1 and 1 <= nc < cols - 1:
                if (nr, nc) not in visited:
                    neighbors.append((dr, dc))
        if neighbors:
            dr, dc = random.choice(neighbors)
            next_r, next_c = current_r + dr, current_c + dc
            mid_r, mid_c = current_r + dr // 2, current_c + dc // 2
            maze[mid_r][mid_c] = 0
            maze[next_r][next_c] = 0
            visited.add((next_r, next_c))
            stack.append((next_r, next_c))
        else:
            stack.pop()
    
    for r in range(1, rows - 1, 2):
        for c in range(1, cols - 1, 2):
            if maze[r][c] == 0:
                connections = 0
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    if maze[r + dr][c + dc] == 0: connections += 1
                if connections <= 1:
                    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nr, nc = r + dr * 2, c + dc * 2
                        if 1 <= nr < rows - 1 and 1 <= nc < cols - 1 and maze[nr][nc] == 0:
                            maze[r + dr][c + dc] = 0
                            break
    return maze

# Generate denser maze for Level 2 and 3
def generate_maze_dense(rows, cols):
    if rows % 2 == 0: rows += 1
    if cols % 2 == 0: cols += 1
    maze = [[1 for _ in range(cols)] for _ in range(rows)]
    start_r, start_c = 1, 1
    maze[start_r][start_c] = 0
    stack = [(start_r, start_c)]
    visited = set()
    visited.add((start_r, start_c))
    
    while stack:
        current_r, current_c = stack[-1]
        neighbors = []
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        random.shuffle(directions) 
        found_next = False
        for dr, dc in directions:
            nr, nc = current_r + dr, current_c + dc
            if 1 <= nr < rows - 1 and 1 <= nc < cols - 1:
                if (nr, nc) not in visited:
                    mid_r, mid_c = current_r + dr // 2, current_c + dc // 2
                    maze[mid_r][mid_c] = 0
                    maze[nr][nc] = 0
                    visited.add((nr, nc))
                    stack.append((nr, nc))
                    found_next = True
                    break
        if not found_next:
            stack.pop()
            
    for _ in range(int(rows*cols*0.05)):
        r = random.randrange(1, rows-1)
        c = random.randrange(1, cols-1)
        if maze[r][c] == 1:
            maze[r][c] = 0

    return maze

# Validate level has path from start to exit (with optional shield requirement)
def is_valid_level(maze, exit_type, shield_needed=False):
    rows = len(maze)
    cols = len(maze[0])
    start = (1, 1)
    exit_pos = None
    shield_pos = None
    
    for r in range(rows):
        for c in range(cols):
            if maze[r][c] == exit_type: exit_pos = (r, c)
            elif maze[r][c] == 9: shield_pos = (r, c)

    if exit_pos is None: return False

    def bfs(allow_traps, target):
        q = [start]
        visited = set([start])
        while len(q) > 0:
            r, c = q.pop(0)
            if (r, c) == target: return True
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    tile = maze[nr][nc]
                    if (nr, nc) not in visited:
                        if tile == 1: continue
                        if tile == 2 and not allow_traps: continue
                        visited.add((nr, nc))
                        q.append((nr, nc))
        return False

    if bfs(allow_traps=False, target=exit_pos): return True
    
    if shield_needed:
        if shield_pos is None: return False
        if not bfs(allow_traps=False, target=shield_pos): return False
        
        q = [shield_pos]
        visited = set([shield_pos])
        while len(q) > 0:
            r, c = q.pop(0)
            if (r, c) == exit_pos: return True
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    tile = maze[nr][nc]
                    if (nr, nc) not in visited:
                        if tile == 1: continue
                        visited.add((nr, nc))
                        q.append((nr, nc))
        return False
        
    return bfs(allow_traps=True, target=exit_pos)

# Generate level layout based on current level
def generate_level():
    global state
    
    if state['level'] == 1:
        rows, cols = 13, 15
    elif state['level'] == 2:
        rows, cols = 21, 25
    else:  # Level 3 - Boss Level
        rows, cols = 25, 29

    while True:
        empty_spots = []
        
        if state['level'] == 1:
            maze = generate_maze_dfs(rows, cols)
            exit_r, exit_c = rows - 2, cols - 2
            maze[exit_r][exit_c] = 10

            for r in range(rows):
                for c in range(cols):
                    if maze[r][c] == 0 and (r, c) not in [(1,1),(exit_r,exit_c)]:
                        empty_spots.append((r, c))

            items = [2, 2, 3, 4, 5, 6, 7, 8, 9, 9]
            for item in items:
                if not empty_spots: break
                pos = random.choice(empty_spots)
                maze[pos[0]][pos[1]] = item
                empty_spots.remove(pos)

            if is_valid_level(maze, 10, shield_needed=True):
                return maze
                
        elif state['level'] == 2:
            maze = generate_maze_dense(rows, cols)
            
            exit_r, exit_c = rows - 2, cols - 2
            maze[exit_r][exit_c] = 13
            exit_pos = (exit_r, exit_c)

            for r in range(rows):
                for c in range(cols):
                    if maze[r][c] == 0 and (r, c) not in [(1,1), exit_pos]:
                        empty_spots.append((r, c))
            
            num_coins = state['l1_items_total'] if state['l1_items_total'] > 0 else 5
            state['total_coins_lvl2'] = num_coins
            items = [2] * 8
            items += [11] * num_coins
            items += [12] * 2
            items += [8]
            items += [9] * 8

            for item in items:
                if not empty_spots: break
                pos = random.choice(empty_spots)
                maze[pos[0]][pos[1]] = item
                empty_spots.remove(pos)
            
            if is_valid_level(maze, 13, shield_needed=True):
                 return maze
        
        elif state['level'] == 3:
            maze = generate_maze_dense(rows, cols)
            
            exit_r, exit_c = rows - 2, cols - 2
            maze[exit_r][exit_c] = 14
            exit_pos = (exit_r, exit_c)

            for r in range(rows):
                for c in range(cols):
                    if maze[r][c] == 0 and (r, c) not in [(1,1), exit_pos]:
                        empty_spots.append((r, c))
            
            items = [2] * 25
            items += [11] * 15
            items += [8]
            items += [9] * 25

            for item in items:
                if not empty_spots: break
                pos = random.choice(empty_spots)
                maze[pos[0]][pos[1]] = item
                empty_spots.remove(pos)
            
            if is_valid_level(maze, 14, shield_needed=True):
                return maze

LEVEL_MAP = generate_level()
MAP_ROWS = len(LEVEL_MAP)
MAP_COLS = len(LEVEL_MAP[0])

# Progress to next level and reset game state
def next_level():
    global LEVEL_MAP, MAP_ROWS, MAP_COLS, state
    
    if state['level'] == 1:
        state['level'] = 2
        state['l1_items_total'] = state['items_collected']
        state['coins_collected_lvl2'] = 0
        state['time_remaining'] = 180  # 3 MINUTES (180 seconds)
        state['last_time_update'] = time.time()
        
    elif state['level'] == 2:
        # Check if player collected all coins within time limit
        if state['coins_collected_lvl2'] >= state['total_coins_lvl2'] and not state['l2_timer_expired']:
            state['cheat_mode_unlocked'] = True
            print("CHEAT UNLOCKED! Press 'C' in Boss Level to activate!")
        else:
            state['cheat_mode_unlocked'] = False
            print("Entering BOSS LEVEL... (Cheat mode locked)")
        
        state['level'] = 3
        
    state['life'] = 100.0 # Reset life for new level
    state['clash_count'] = 0
    state['pos_x'] = 120
    state['pos_y'] = 120
    state['velocity'] = 0
    state['yaw'] = 90
    state['accelerating'] = False
    state['braking'] = False
    state['turning_left'] = False
    state['turning_right'] = False
    state['boost'] = False
    state['shield'] = False
    state['compass'] = False
    state['cam_yaw_rotate'] = 0 
    
    LEVEL_MAP = generate_level()
    MAP_ROWS = len(LEVEL_MAP)
    MAP_COLS = len(LEVEL_MAP[0])

# Restart the game from level 1
def restart_game():
    global LEVEL_MAP, MAP_ROWS, MAP_COLS, state
    
    state['level'] = 1
    state['pos_x'] = 120
    state['pos_y'] = 120
    state['velocity'] = 0
    state['yaw'] = 90
    state['accelerating'] = False
    state['braking'] = False
    state['turning_left'] = False
    state['turning_right'] = False
    state['boost'] = False
    state['shield'] = False
    state['compass'] = False
    state['items_collected'] = 0
    state['l1_items_total'] = 0
    state['coins_collected_lvl2'] = 0
    state['total_coins_lvl2'] = 0
    state['time_remaining'] = 180
    state['last_time_update'] = time.time()
    state['game_over'] = False
    state['cam_yaw_rotate'] = 0
    state['cheat_mode_unlocked'] = False
    state['cheat_active'] = False
    state['l2_timer_expired'] = False
    state['victory'] = False
    state['life'] = 100.0
    state['clash_count'] = 0
    state['last_clash_time'] = 0
    state['shield_bumps'] = 0
    
    LEVEL_MAP = generate_level()
    MAP_ROWS = len(LEVEL_MAP)
    MAP_COLS = len(LEVEL_MAP[0])
    
    print("Game restarted!")

# Draw text on screen at given position
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1,1,1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    
    # Set up an orthographic projection that matches window coordinates
    gluOrtho2D(0, W_WIDTH, 0, W_HEIGHT)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    # Draw text at (x, y) in screen coordinates
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    
    # Restore original projection and modelview matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

# Draw vegetable collectibles (tomato, carrot, brinjal, pumpkin, cucumber)
def draw_vegetable(veg_type):
    if veg_type == 3:  # Tomato
        glColor3f(0.9, 0.1, 0.1)
        glutSolidSphere(8, 10, 10)
        glColor3f(0.2, 0.6, 0.2)
        glPushMatrix()
        glTranslatef(0, 0, 8)
        glScalef(0.3, 0.3, 0.5)
        glutSolidCube(5)
        glPopMatrix()
        
    elif veg_type == 4:  # Carrot
        glColor3f(1.0, 0.5, 0.0)
        glPushMatrix()
        glRotatef(-90, 1, 0, 0)
        glRotatef(-90, 1, 0, 0)
        # glutSolidCone(4, 16, 10, 10) -> Cylinder with top=0
        gluCylinder(gluNewQuadric(), 4, 0, 16, 10, 10)
        glPopMatrix()
        glColor3f(0.2, 0.7, 0.2)
        for i in range(4):
            angle = i * 90
            rad = math.radians(angle)
            glPushMatrix()
            glTranslatef(3 * math.cos(rad), 3 * math.sin(rad), 2)
            glScalef(0.2, 0.2, 1.0)
            glutSolidCube(8)
            glPopMatrix()
            
    elif veg_type == 5:  # Brinjal
        glColor3f(0.3, 0.0, 0.4)
        glPushMatrix()
        glScalef(1.0, 1.0, 1.5)
        glutSolidSphere(7, 10, 10)
        glPopMatrix()
        glColor3f(0.2, 0.5, 0.2)
        glPushMatrix()
        glTranslatef(0, 0, 12)
        glTranslatef(0, 0, 12)
        # glutSolidCone(3, 5, 8, 8)
        gluCylinder(gluNewQuadric(), 3, 0, 5, 8, 8)
        glPopMatrix()
        
    elif veg_type == 6:  # Pumpkin
        glColor3f(1.0, 0.6, 0.0)
        glutSolidSphere(10, 12, 12)
        glColor3f(0.9, 0.5, 0.0)
        for i in range(6):
            angle = i * 60
            glPushMatrix()
            glRotatef(angle, 0, 0, 1)
            glTranslatef(10, 0, 0)
            glScalef(0.1, 0.5, 1.0)
            glutSolidSphere(8, 8, 8)
            glPopMatrix()
        glColor3f(0.4, 0.3, 0.1)
        glPushMatrix()
        glTranslatef(0, 0, 10)
        gluCylinder(gluNewQuadric(), 3, 2, 8, 8, 8)
        glPopMatrix()
        
    elif veg_type == 7:  # Cucumber
        glColor3f(0.2, 0.6, 0.2)
        glPushMatrix()
        glRotatef(90, 1, 0, 0)
        glScalef(1.0, 1.0, 2.0)
        gluCylinder(gluNewQuadric(), 4, 3, 8, 10, 10)
        glPopMatrix()
        glColor3f(0.15, 0.5, 0.15)
        for i in range(8):
            z_pos = i * 2 - 8
            glPushMatrix()
            glTranslatef(3, 0, z_pos)
            glutSolidSphere(1.5, 6, 6)
            glPopMatrix()

# Draw trees (mango, coconut, banana)
def draw_tree(tree_type, x, y):
    glPushMatrix()
    glTranslatef(x, y, 0)
    
    glColor3f(0.4, 0.25, 0.1)
    glPushMatrix()
    glTranslatef(0, 0, 25)
    gluCylinder(gluNewQuadric(), 8, 6, 50, 8, 8)
    glPopMatrix()
    
    if tree_type == 'mango':
        glColor3f(0.2, 0.6, 0.2)
        glPushMatrix()
        glTranslatef(0, 0, 70)
        glutSolidSphere(35, 10, 10)
        glPopMatrix()
        glColor3f(1.0, 0.7, 0.0)
        for i in range(5):
            angle = i * 72
            rad = math.radians(angle)
            glPushMatrix()
            glTranslatef(20 * math.cos(rad), 20 * math.sin(rad), 65)
            glutSolidSphere(4, 8, 8)
            glPopMatrix()
            
    elif tree_type == 'coconut':
        glColor3f(0.1, 0.5, 0.1)
        for i in range(6):
            angle = i * 60
            rad = math.radians(angle)
            glPushMatrix()
            glTranslatef(0, 0, 75)
            glRotatef(angle, 0, 0, 1)
            glRotatef(-30, 0, 1, 0)
            glScalef(0.3, 0.3, 2.5)
            glutSolidCube(20)
            glPopMatrix()
        glColor3f(0.6, 0.4, 0.2)
        for i in range(4):
            angle = i * 90
            rad = math.radians(angle)
            glPushMatrix()
            glTranslatef(12 * math.cos(rad), 12 * math.sin(rad), 70)
            glutSolidSphere(6, 8, 8)
            glPopMatrix()
            
    elif tree_type == 'banana':
        glColor3f(0.3, 0.7, 0.2)
        for i in range(8):
            angle = i * 45
            rad = math.radians(angle)
            glPushMatrix()
            glTranslatef(0, 0, 50)
            glRotatef(angle, 0, 0, 1)
            glRotatef(-20, 0, 1, 0)
            glScalef(0.6, 0.2, 1.5)
            glutSolidCube(25)
            glPopMatrix()
        glColor3f(0.9, 0.8, 0.1)
        glPushMatrix()
        glTranslatef(0, 0, 45)
        glScalef(1, 1, 1.5)
        glutSolidSphere(8, 8, 8)
        glPopMatrix()
    
    glPopMatrix()

# Draw village huts
def draw_hut(x, y):
    glPushMatrix()
    glTranslatef(x, y, 0)
    
    glColor3f(0.7, 0.5, 0.3)
    glPushMatrix()
    glTranslatef(0, 0, 20)
    glScalef(1.2, 1.0, 0.8)
    glutSolidCube(40)
    glPopMatrix()
    
    glColor3f(0.8, 0.7, 0.4)
    glPushMatrix()
    glTranslatef(0, 0, 45)
    glRotatef(-90, 1, 0, 0)
    glRotatef(-90, 1, 0, 0)
    # glutSolidCone(35, 25, 10, 10)
    gluCylinder(gluNewQuadric(), 35, 0, 25, 10, 10)
    glPopMatrix()
    
    glColor3f(0.3, 0.2, 0.1)
    glPushMatrix()
    glTranslatef(0, -20, 15)
    glScalef(0.3, 0.05, 0.6)
    glutSolidCube(20)
    glPopMatrix()
    
    glColor3f(0.4, 0.6, 0.8)
    glPushMatrix()
    glTranslatef(15, -20, 25)
    glScalef(0.05, 0.05, 0.3)
    glutSolidCube(15)
    glPopMatrix()
    
    glPopMatrix()

# Draw pond with animated ducks
def draw_pond(x, y):
    glPushMatrix()
    glTranslatef(x, y, 0)
    
    glColor3f(0.2, 0.4, 0.7)
    glPushMatrix()
    glTranslatef(0, 0, -0.5)
    glScalef(2.5, 1.8, 0.03)
    glutSolidSphere(30, 20, 20)
    glPopMatrix()
    
    t = time.time()
    
    for i in range(3):
        angle = (t + i * 2) * 0.5
        duck_x = 40 * math.cos(angle + i * 2)
        duck_y = 28 * math.sin(angle + i * 2)
        
        glPushMatrix()
        glTranslatef(duck_x, duck_y, 2)
        
        glColor3f(0.95, 0.95, 0.7)
        glutSolidSphere(6, 8, 8)
        
        glColor3f(0.9, 0.9, 0.6)
        glPushMatrix()
        glTranslatef(5, 0, 3)
        glutSolidSphere(4, 8, 8)
        glPopMatrix()
        
        glColor3f(1.0, 0.5, 0.0)
        glPushMatrix()
        glTranslatef(8, 0, 3)
        glRotatef(90, 0, 1, 0)
        glRotatef(90, 0, 1, 0)
        gluCylinder(gluNewQuadric(), 2, 0, 3, 6, 6)
        glPopMatrix()
        
        glPopMatrix()
    
    glPopMatrix()

# Draw city buildings
def draw_city_building(x, y, width, depth, height, color, windows=True):
    glPushMatrix()
    glTranslatef(x, y, 0)
    
    # Building body
    glColor3f(*color)
    glPushMatrix()
    glTranslatef(0, 0, height/2)
    glScalef(width/TILE_SIZE, depth/TILE_SIZE, height/TILE_SIZE)
    glutSolidCube(TILE_SIZE)
    glPopMatrix()
    
    glPopMatrix()

# Draw city trees
def draw_city_tree(x, y):
    glPushMatrix()
    glTranslatef(x, y, 0)
    
    # Trunk
    glColor3f(0.4, 0.25, 0.1)
    glPushMatrix()
    glTranslatef(0, 0, 15)
    gluCylinder(gluNewQuadric(), 4, 3, 30, 8, 8)
    glPopMatrix()
    
    # Foliage
    glColor3f(0.2, 0.6, 0.2)
    glPushMatrix()
    glTranslatef(0, 0, 40)
    glutSolidSphere(20, 10, 10)
    glPopMatrix()
    
    glPopMatrix()

# Draw street lamps
def draw_street_lamp(x, y):
    glPushMatrix()
    glTranslatef(x, y, 0)
    
    # Pole
    glColor3f(0.3, 0.3, 0.3)
    glPushMatrix()
    glTranslatef(0, 0, 40)
    gluCylinder(gluNewQuadric(), 2, 2, 80, 8, 8)
    glPopMatrix()
    
    # Lamp head
    glColor3f(0.2, 0.2, 0.2)
    glPushMatrix()
    glTranslatef(0, 0, 120)
    glutSolidSphere(8, 10, 10)
    glPopMatrix()
    
    # Light glow
    glColor3f(1.0, 1.0, 0.7)
    glPushMatrix()
    glTranslatef(0, 0, 120)
    glutSolidSphere(6, 10, 10)
    glPopMatrix()
    
    glPopMatrix()

def draw_city_environment():
    building_colors = [
        (0.85, 0.75, 0.65),  
        (0.95, 0.85, 0.75), 
        (0.9, 0.7, 0.6),     
        (0.8, 0.6, 0.5),     
        (0.75, 0.55, 0.45),  
        (0.95, 0.6, 0.6),    
        (0.7, 0.5, 0.4), 
    ]
    
    # Position buildings in the boundary area (outside maze, inside the black roads)
    road_width = 150
    
    # Left side buildings (in the left boundary area)
    left_x = -road_width / 2
    left_heights = [220, 280, 200, 250]
    for i, y_pos in enumerate([TILE_SIZE * 2, TILE_SIZE * 6, TILE_SIZE * 10, TILE_SIZE * 14]):
        if y_pos < MAP_ROWS * TILE_SIZE:
            color = building_colors[i % len(building_colors)]
            height = left_heights[i]
            draw_city_building(left_x, y_pos, 100, 100, height, color)
    
    # Right side buildings (in the right boundary area)
    right_x = MAP_COLS * TILE_SIZE + road_width / 2
    right_heights = [240, 200, 260, 230]
    for i, y_pos in enumerate([TILE_SIZE * 3, TILE_SIZE * 7, TILE_SIZE * 11, TILE_SIZE * 15]):
        if y_pos < MAP_ROWS * TILE_SIZE:
            color = building_colors[(i + 2) % len(building_colors)]
            height = right_heights[i]
            draw_city_building(right_x, y_pos, 100, 100, height, color)
    
    # Top side buildings (in the top boundary area)
    top_y = MAP_ROWS * TILE_SIZE + road_width / 2
    top_heights = [210, 270, 230, 250, 220]
    for i, x_pos in enumerate([TILE_SIZE * 4, TILE_SIZE * 8, TILE_SIZE * 12, TILE_SIZE * 16, TILE_SIZE * 20]):
        if x_pos < MAP_COLS * TILE_SIZE:
            color = building_colors[(i + 3) % len(building_colors)]
            height = top_heights[i]
            draw_city_building(x_pos, top_y, 100, 100, height, color)
    
    # Bottom side buildings (in the bottom boundary area)
    bottom_y = -road_width / 2
    bottom_heights = [240, 200, 280, 220, 260]
    for i, x_pos in enumerate([TILE_SIZE * 5, TILE_SIZE * 9, TILE_SIZE * 13, TILE_SIZE * 17, TILE_SIZE * 21]):
        if x_pos < MAP_COLS * TILE_SIZE:
            color = building_colors[(i + 4) % len(building_colors)]
            height = bottom_heights[i]
            draw_city_building(x_pos, bottom_y, 100, 100, height, color)
    
    # Trees positioned in boundary area
    tree_positions = [
        (-road_width / 3, TILE_SIZE * 4), (-road_width / 3, TILE_SIZE * 8), 
        (-road_width / 3, TILE_SIZE * 12), (-road_width / 3, TILE_SIZE * 16),
        (MAP_COLS * TILE_SIZE + road_width / 3, TILE_SIZE * 5),
        (MAP_COLS * TILE_SIZE + road_width / 3, TILE_SIZE * 13),
        (TILE_SIZE * 6, MAP_ROWS * TILE_SIZE + road_width / 3),
        (TILE_SIZE * 10, MAP_ROWS * TILE_SIZE + road_width / 3),
        (TILE_SIZE * 14, MAP_ROWS * TILE_SIZE + road_width / 3),
        (TILE_SIZE * 7, -road_width / 3), (TILE_SIZE * 11, -road_width / 3), 
        (TILE_SIZE * 15, -road_width / 3),
    ]
    
    for x, y in tree_positions:
        draw_city_tree(x, y)
    
    # Street lamps positioned in boundary area
    lamp_positions = [
        (-road_width / 4, TILE_SIZE * 3), (-road_width / 4, TILE_SIZE * 9),
        (-road_width / 4, TILE_SIZE * 15),
        (MAP_COLS * TILE_SIZE + road_width / 4, TILE_SIZE * 4),
        (MAP_COLS * TILE_SIZE + road_width / 4, TILE_SIZE * 10),
        (MAP_COLS * TILE_SIZE + road_width / 4, TILE_SIZE * 16),
        (TILE_SIZE * 8, MAP_ROWS * TILE_SIZE + road_width / 4),
        (TILE_SIZE * 12, MAP_ROWS * TILE_SIZE + road_width / 4),
        (TILE_SIZE * 16, MAP_ROWS * TILE_SIZE + road_width / 4),
        (TILE_SIZE * 9, -road_width / 4), (TILE_SIZE * 13, -road_width / 4),
    ]
    
    for x, y in lamp_positions:
        draw_street_lamp(x, y)

# Draw village environment with trees, huts, and ponds
def draw_environment():
    trees = [
        # Left side (outside)
        ('mango', -150, 200), ('coconut', -100, 400), ('banana', -120, 600),
        ('mango', -150, 800), ('coconut', -130, 100), ('banana', -140, 300),
        ('mango', -110, 500), ('coconut', -125, 700), ('banana', -135, 900),
        ('coconut', MAP_COLS * TILE_SIZE + 100, 200), ('banana', MAP_COLS * TILE_SIZE + 120, 450),
        ('mango', MAP_COLS * TILE_SIZE + 100, 700), ('coconut', MAP_COLS * TILE_SIZE + 130, 100),
        ('banana', MAP_COLS * TILE_SIZE + 110, 350), ('mango', MAP_COLS * TILE_SIZE + 140, 600),
        ('coconut', MAP_COLS * TILE_SIZE + 125, 850),
        ('coconut', 200, MAP_ROWS * TILE_SIZE + 120), ('banana', 500, MAP_ROWS * TILE_SIZE + 100),
        ('mango', 800, MAP_ROWS * TILE_SIZE + 130), ('coconut', 350, MAP_ROWS * TILE_SIZE + 140),
        ('banana', 650, MAP_ROWS * TILE_SIZE + 110), ('mango', 950, MAP_ROWS * TILE_SIZE + 125),
        ('coconut', 300, -150), ('banana', 600, -120), ('mango', 900, -150),
        ('coconut', 150, -130), ('banana', 450, -140), ('mango', 750, -125),
        ('coconut', 1050, -135),
        ('mango', -170, -170), ('coconut', MAP_COLS * TILE_SIZE + 170, -170),
        ('banana', -170, MAP_ROWS * TILE_SIZE + 170), ('mango', MAP_COLS * TILE_SIZE + 170, MAP_ROWS * TILE_SIZE + 170)
    ]
    
    for tree_type, x, y in trees:
        draw_tree(tree_type, x, y)
    
    huts = [
        (-180, 100), (-170, 500), (MAP_COLS * TILE_SIZE + 150, 300),
        (MAP_COLS * TILE_SIZE + 160, 600), (200, -180), (700, -170),
        (400, MAP_ROWS * TILE_SIZE + 150), (-190, 750), (MAP_COLS * TILE_SIZE + 170, 150),
        (500, -190), (MAP_ROWS * TILE_SIZE + 160, 800)
    ]
    
    for x, y in huts:
        draw_hut(x, y)
    
    ponds = [
        (-180, 350), (MAP_COLS * TILE_SIZE + 150, 500),
        (450, -180), (300, MAP_ROWS * TILE_SIZE + 150),
        (-200, 650), (MAP_COLS * TILE_SIZE + 180, 800)
    ]
    
    for x, y in ponds:
        draw_pond(x, y)

# Draw tricycle driver character
def draw_driver():
    glPushMatrix()
    glColor3f(0.2, 0.4, 0.7)
    glPushMatrix()
    glTranslatef(0, 0, 2)
    glRotatef(-20, 1, 0, 0)
    gluCylinder(gluNewQuadric(), 3.5, 3.5, 12, 10, 10)
    glPopMatrix()
    glColor3f(0.7, 0.7, 0.8)
    glPushMatrix()
    glTranslatef(0, -1, 14)
    glScalef(1, 0.8, 1.2)
    glutSolidCube(8)
    glPopMatrix()
    glColor3f(0.8, 0.6, 0.4)
    glPushMatrix()
    glTranslatef(0, -1, 22)
    glutSolidSphere(3.5, 10, 10)
    glPopMatrix()
    glColor3f(0.4, 0.3, 0.2)
    glPushMatrix()
    glTranslatef(0, 0, 24.5)
    glScalef(1, 1.2, 0.5)
    glutSolidSphere(3.6, 10, 10)
    glPopMatrix()
    glPopMatrix()

# Draw player's tricycle with shield effect
def draw_tricycle():
    glPushMatrix()
    glTranslatef(state['pos_x'], state['pos_y'], 0)
    glRotatef(state['yaw'], 0, 0, 1)
    if state['shield'] and state['cam_mode'] == 0:
        glColor4f(0, 1, 0, 0.2)
        glutSolidSphere(35, 10, 10)
    glPushMatrix()
    glTranslatef(-15, 0, 8)
    glColor3f(0.55, 0.35, 0.2)
    glPushMatrix()
    glScalef(2.5, 2.2, 1.5)
    glutSolidCube(12)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(0, 0, 8)
    glColor3f(1.0, 0.5, 0.0)
    glPushMatrix()
    glTranslatef(5, 5, 0)
    glutSolidSphere(5, 8, 8)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(-4, 3, 0)
    glutSolidSphere(6, 8, 8)
    glPopMatrix()
    glColor3f(0.3, 0.7, 0.3)
    glPushMatrix()
    glTranslatef(6, -6, 1)
    glScalef(0.8, 1.5, 0.8)
    glutSolidSphere(4, 8, 8)
    glPopMatrix()
    glPopMatrix()
    glColor3f(0.1, 0.1, 0.1)
    for side in [14, -14]:
        glPushMatrix()
        glTranslatef(0, side, -4)
        glRotatef(90, 1, 0, 0)
        glRotatef(state['wheel_rot'], 0, 0, 1)
        glutSolidCube(3)
        glPopMatrix()
    glPopMatrix()
    glPushMatrix()
    glTranslatef(15, 0, 0)
    glRotatef(state['steer_angle'], 0, 0, 1)
    glColor3f(0.3, 0.3, 0.3)
    glPushMatrix()
    glTranslatef(-10, 0, 8)
    glScalef(3, 0.3, 0.3)
    glutSolidCube(5)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(2, 0, 8)
    glScalef(0.3, 0.3, 3)
    glutSolidCube(5)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(2, 0, 16)
    glRotatef(90, 1, 0, 0)
    glScalef(0.3, 0.3, 5)
    glutSolidCube(5)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(-5, 0, 9)
    draw_driver()
    glPopMatrix()
    glColor3f(0.1, 0.1, 0.1)
    glPushMatrix()
    glTranslatef(5, 0, 4)
    glRotatef(90, 1, 0, 0)
    glRotatef(state['wheel_rot'], 0, 0, 1)
    glutSolidCube(3) # Placeholder for wheel using Cube
    # glutSolidTorus(1.5, 7, 10, 10)
    glPopMatrix()
    glPopMatrix()
    glPopMatrix()

# Draw brick walls for different levels
def draw_brick_wall(height):
    if state['level'] == 1:
        brick_color = (0.75, 0.25, 0.15) 
        mortar_color = (0.8, 0.8, 0.75)
        
        glPushMatrix()
        glColor3f(*brick_color)
        glTranslatef(0, 0, height/2)
        glScalef(1.0, 1.0, height/TILE_SIZE)
        glutSolidCube(TILE_SIZE)
        
        glColor3f(*mortar_color)
        glScalef(1.02, 1.02, 0.95)
        glPopMatrix()
    else:
        wall_color = (0.3, 0.2, 0.35)
        seam_color = (0.2, 0.2, 0.2)
        
        glPushMatrix()
        glColor3f(*wall_color)
        glTranslatef(0, 0, height/2)
        glScalef(1.0, 1.0, height/TILE_SIZE)
        glutSolidCube(TILE_SIZE)
        glPopMatrix()

# Draw collectible coins
def draw_coin():
    glColor3f(1.0, 0.84, 0.0) 
    glPushMatrix()
    glTranslatef(0,0, 10)
    glRotatef(time.time() * 100 % 360, 0, 0, 1)
    gluCylinder(gluNewQuadric(), 5, 5, 4, 10, 1)
    glColor3f(1.0, 1.0, 0.0) 
    glutSolidSphere(2.5, 10, 10)
    glPopMatrix()

# Draw time booster power-ups
def draw_time_booster():
    glColor3f(0.2, 0.4, 1.0) 
    glPushMatrix()
    glTranslatef(0,0, 12)
    glRotatef(time.time() * 80 % 360, 0, 1, 0) 
    glRotatef(time.time() * 80 % 360, 0, 1, 0) 
    # glutSolidTorus(2, 6, 8, 20) -> Cylinder
    gluCylinder(gluNewQuadric(), 6, 6, 4, 8, 1)
    
    glColor3f(0.8, 0.9, 1.0) 
    glutSolidSphere(4, 10, 10)
    
    glColor3f(0.1, 0.1, 0.1)
    glPushMatrix()
    glTranslatef(0, 0, 4.5)
    glScalef(1, 3, 1)
    glutSolidCube(1) 
    glPopMatrix()
    glPushMatrix()
    glTranslatef(1, 0, 4.5)
    glRotatef(90, 0, 0, 1)
    glScalef(1, 2, 1)
    glutSolidCube(1) 
    glPopMatrix()
    glPopMatrix()

# Draw magical door exit for Level 2
def draw_magical_door():
    glPushMatrix()
    glColor3f(0.6, 0.2, 0.8) 
    glTranslatef(0, 0, TILE_SIZE/2)
    glScalef(0.2, 1.2, 1.5)
    glutSolidCube(TILE_SIZE)
    
    glPushMatrix()
    glTranslatef(5, 0, 0) 
    glScalef(0.1, 0.8, 0.8)
    
    pulse = (math.sin(time.time() * 3) + 1) / 2 
    glColor3f(0.2 + pulse*0.4, 0.8, 1.0 - pulse*0.4) 
    
    glutSolidSphere(TILE_SIZE/2, 15, 15)
    glPopMatrix()
    glPopMatrix()

# Draw level environment and tiles
def draw_level():
    # Beige for level 1, black for level 2 and boss level
    if state['level'] == 1:
        glColor3f(0.93, 0.91, 0.84)
    else:
        glColor3f(0.0, 0.0, 0.0)

    floor_margin = 0 if state['level'] == 1 else 200
    
    glBegin(GL_QUADS)
    glVertex3f(-floor_margin, -floor_margin, -1)
    glVertex3f(MAP_COLS * TILE_SIZE + floor_margin, -floor_margin, -1)
    glVertex3f(MAP_COLS * TILE_SIZE + floor_margin, MAP_ROWS * TILE_SIZE + floor_margin, -1)
    glVertex3f(-floor_margin, MAP_ROWS * TILE_SIZE + floor_margin, -1)
    glEnd()
    
    border = 200
    
    if state['level'] == 1:
        glColor3f(0.6, 0.8, 0.4)
        glBegin(GL_QUADS)
        glVertex3f(-border, -border, -2)
        glVertex3f(0, -border, -2)
        glVertex3f(0, MAP_ROWS * TILE_SIZE + border, -2)
        glVertex3f(-border, MAP_ROWS * TILE_SIZE + border, -2)
        glVertex3f(MAP_COLS * TILE_SIZE, -border, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + border, -border, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + border, MAP_ROWS * TILE_SIZE + border, -2)
        glVertex3f(MAP_COLS * TILE_SIZE, MAP_ROWS * TILE_SIZE + border, -2)
        glVertex3f(-border, MAP_ROWS * TILE_SIZE, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + border, MAP_ROWS * TILE_SIZE, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + border, MAP_ROWS * TILE_SIZE + border, -2)
        glVertex3f(-border, MAP_ROWS * TILE_SIZE + border, -2)
        glVertex3f(-border, -border, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + border, -border, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + border, 0, -2)
        glVertex3f(-border, 0, -2)
        glEnd()
        
        draw_environment()

    else:
        glColor3f(0.0, 0.0, 0.0)  # Black boundary/sky for level 2 and 3
        road_width = 150
        
        glBegin(GL_QUADS)
        glVertex3f(-road_width, -road_width, -2)
        glVertex3f(0, -road_width, -2)
        glVertex3f(0, MAP_ROWS * TILE_SIZE + road_width, -2)
        glVertex3f(-road_width, MAP_ROWS * TILE_SIZE + road_width, -2)
        glVertex3f(MAP_COLS * TILE_SIZE, -road_width, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + road_width, -road_width, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + road_width, MAP_ROWS * TILE_SIZE + road_width, -2)
        glVertex3f(MAP_COLS * TILE_SIZE, MAP_ROWS * TILE_SIZE + road_width, -2)
        # Top road
        glVertex3f(-road_width, MAP_ROWS * TILE_SIZE, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + road_width, MAP_ROWS * TILE_SIZE, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + road_width, MAP_ROWS * TILE_SIZE + road_width, -2)
        glVertex3f(-road_width, MAP_ROWS * TILE_SIZE + road_width, -2)
        # Bottom road
        glVertex3f(-road_width, -road_width, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + road_width, -road_width, -2)
        glVertex3f(MAP_COLS * TILE_SIZE + road_width, 0, -2)
        glVertex3f(-road_width, 0, -2)
        glEnd()
        
        draw_city_environment()

    for r in range(MAP_ROWS):
        for c in range(MAP_COLS):
            tile = LEVEL_MAP[r][c]
            cx = c * TILE_SIZE + TILE_SIZE / 2
            cy = r * TILE_SIZE + TILE_SIZE / 2
            glPushMatrix()
            glTranslatef(cx, cy, 0)
            
            if tile == 1:
                wall_height = 120
                # Use green walls for all levels
                glColor3f(0.2, 0.5, 0.2)
                glPushMatrix()
                glTranslatef(0, 0, wall_height/2)
                glScalef(1.0, 1.0, 1.5)
                glutSolidCube(TILE_SIZE)
                glPopMatrix()
                glColor3f(0.3, 0.65, 0.3)
                glPushMatrix()
                glTranslatef(0, 0, wall_height)
                glScalef(0.95, 0.95, 0.4)
                glutSolidCube(TILE_SIZE)
                glPopMatrix()
                    
            elif tile == 2:
                glColor3f(0.1, 0.1, 0.1)
                gluCylinder(gluNewQuadric(), 16, 16, 3, 10, 10)
                if state['level'] == 2:
                     glColor4f(0.8, 0.8, 0.8, 0.3)
                     glPushMatrix()
                     glTranslatef(0,0, 5 + math.sin(time.time()*5)*2)
                     glutSolidSphere(4, 8, 8)
                     glPopMatrix()
                
            elif tile in [3, 4, 5, 6, 7]:  # Vegetables
                draw_vegetable(tile)
                
            elif tile == 8:  # Compass
                glColor3f(0.8, 0.6, 0.2)
                glPushMatrix()
                glTranslatef(0, 0, 10)
                glRotatef(time.time() * 50 % 360, 0, 0, 1)
                gluCylinder(gluNewQuadric(), 12, 12, 3, 20, 1)
                glPopMatrix()
                glColor3f(0.9, 0.1, 0.1)
                glPushMatrix()
                glTranslatef(0, 0, 13)
                glRotatef(-90, 1, 0, 0)
                gluCylinder(gluNewQuadric(), 2, 0, 8, 10, 10)
                glPopMatrix()
                
            elif tile == 9:  # Shield
                glColor3f(0.7, 0.7, 0.9)
                glPushMatrix()
                glTranslatef(0, 0, 15)
                glRotatef(time.time() * 30 % 360, 0, 0, 1)
                glScalef(1.0, 1.2, 0.3)
                glutSolidSphere(15, 12, 12)
                glPopMatrix()
                glColor3f(0.9, 0.9, 1.0)
                glPushMatrix()
                glTranslatef(0, 0, 15)
                glRotatef(time.time() * 30 % 360, 0, 0, 1)
                glScalef(0.6, 0.7, 0.2)
                glutSolidSphere(15, 12, 12)
                glPopMatrix()
                
            elif tile == 10 and state['level'] == 1:
                glColor3f(0.6, 0.3, 0.1)
                glPushMatrix()
                glTranslatef(TILE_SIZE/2 - 5, 0, 0)
                glScalef(0.15, 1.2, 2.5)
                glutSolidCube(TILE_SIZE)
                glPopMatrix()
                glPushMatrix()
                glTranslatef(-TILE_SIZE/2 + 5, 0, 0)
                glScalef(0.15, 1.2, 2.5)
                glutSolidCube(TILE_SIZE)
                glPopMatrix()
                glPushMatrix()
                glTranslatef(0, 0, TILE_SIZE * 1.8)
                glScalef(1.2, 1.2, 0.2)
                glutSolidCube(TILE_SIZE)
                glPopMatrix()
                
            elif tile == 11:
                 draw_coin()
            elif tile == 12 and state['level'] == 2:
                 draw_time_booster()
            elif tile == 13 and state['level'] == 2:
                 draw_magical_door()
            elif tile == 14 and state['level'] == 3:
                glPushMatrix()
                glColor3f(1.0, 0.84, 0.0)
                glTranslatef(0, 0, TILE_SIZE/2)
                
                glPushMatrix()
                glRotatef(time.time() * 50 % 360, 0, 0, 1)
                gluCylinder(gluNewQuadric(), TILE_SIZE/2, TILE_SIZE/2, 8, 20, 1)
                glPopMatrix()
                
                pulse = (math.sin(time.time() * 4) + 1) / 2
                glColor3f(1.0, pulse, 0.0)
                glutSolidSphere(TILE_SIZE/3, 20, 20)
                glPopMatrix()

            glPopMatrix()

# Setup camera view based on camera mode
def setupCamera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fovY, W_WIDTH / W_HEIGHT, 1.0, 6000)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    rad = math.radians(state['yaw'])

    if state['cam_mode'] == 0:
        if state['cam_locked']:
            dist_y = 400
            height_z = 1500 if state['level'] == 1 else 2200
            
            cam_x = state['pos_x']
            cam_y = state['pos_y'] - dist_y
            cam_z = height_z
            
            gluLookAt(
                cam_x, cam_y, cam_z,
                state['pos_x'], state['pos_y'], 0,
                0, 0, 1
            )
        else:
            cx = (MAP_COLS * TILE_SIZE) / 2
            cy = (MAP_ROWS * TILE_SIZE) / 2
            dist_y = 1200 if state['level'] == 1 else 1800
            height_z = 1500 if state['level'] == 1 else 2200
            
            gluLookAt(
                cx, cy - dist_y, height_z,
                cx, cy, 0,
                0, 0, 1
            )

    else:
        target_cam_distance = 60
        actual_cam_distance = 10 
        
        for d in range(10, target_cam_distance + 1, 5):
            t_x = state['pos_x'] - d * math.cos(rad)
            t_y = state['pos_y'] - d * math.sin(rad)
            
            c = int(t_x // TILE_SIZE)
            r = int(t_y // TILE_SIZE)
            
            is_wall = False
            if 0 <= r < MAP_ROWS and 0 <= c < MAP_COLS:
                if LEVEL_MAP[r][c] == 1:
                    is_wall = True
            
            if is_wall:
                break 
            else:
                actual_cam_distance = d 
        cam_height = 55 + state['cam_pitch_offset']
        cam_x = state['pos_x'] - actual_cam_distance * math.cos(rad)
        cam_y = state['pos_y'] - actual_cam_distance * math.sin(rad)
        cam_z = cam_height
        look_rad = math.radians(state['yaw'] + state['cam_yaw_rotate'])
        look_x = cam_x + 120 * math.cos(look_rad)
        look_y = cam_y + 120 * math.sin(look_rad)
        look_z = 35
        gluLookAt(
            cam_x, cam_y, cam_z,
            look_x, look_y, look_z,
            0, 0, 1
        )

# Handle keyboard input
def keyboardListener(key, x, y):
    global state
    if state['game_over']: return
    if key == b'w' or key == b'W':
        state['accelerating'] = True
    if key == b's' or key == b'S':
        state['braking'] = True
    if key == b'a' or key == b'A':
        state['turning_left'] = True
    if key == b'd' or key == b'D':
        state['turning_right'] = True
    if key == b' ':
        state['boost'] = True
    if key == b'v' or key == b'V':
        state['cam_mode'] = 1 - state['cam_mode']
    if key == b'i' or key == b'I':
        if state['level'] == 1:
            next_level()
    if key == b't' or key == b'T':
        if state['cam_mode'] == 1:
            state['cam_yaw_rotate'] = (state['cam_yaw_rotate'] + 5) % 360
    if key == b'r' or key == b'R':
        if state['cam_mode'] == 0:
            state['cam_locked'] = not state['cam_locked']
            if state['cam_locked']:
                print("Camera LOCKED - Following Player")
            else:
                print("Camera UNLOCKED - Centered View")
    if key == b'c' or key == b'C':
        if state['level'] == 3 and state['cheat_mode_unlocked']:
            state['cheat_active'] = not state['cheat_active']
    if key == b'q' or key == b'Q':
        restart_game()
    if key == b'm' or key == b'M':
        if state['level'] < 3:
            state['level'] = 2
            next_level()
            print("Skipped to BOSS LEVEL!")
    if key == b'\x1b':
        glutLeaveMainLoop()

# Handle keyboard key release
def keyboardUpListener(key, x, y):
    global state
    if state['cam_mode'] == 1:
     if key == GLUT_KEY_UP:
        state['cam_pitch_offset'] += 4
     if key == GLUT_KEY_DOWN:
        state['cam_pitch_offset'] -= 4
    if key == b'w' or key == b'W':
        state['accelerating'] = False
    if key == b's' or key == b'S':
        state['braking'] = False
    if key == b'a' or key == b'A':
        state['turning_left'] = False
    if key == b'd' or key == b'D':
        state['turning_right'] = False
    if key == b' ':
        state['boost'] = False

# Handle special keys (arrow keys)
def specialKeyListener(key, x, y):
    global state
    if state['game_over']: return
    if key == GLUT_KEY_LEFT:
        state['cam_yaw_offset'] += 5
    if key == GLUT_KEY_RIGHT:
        state['cam_yaw_offset'] -= 5
    if key == GLUT_KEY_UP:
        state['cam_pitch_offset'] += 5
    if key == GLUT_KEY_DOWN:
        state['cam_pitch_offset'] -= 5

# Main game loop - handles physics and collision detection
def idle():
    global state
    
    if state['game_over']:
        glutPostRedisplay()
        return

    current_time = time.time()
    dt = current_time - state['last_time_update']
    state['last_time_update'] = current_time

    target_fps = 60
    lag_factor = dt * target_fps
    
    if lag_factor > 5.0: lag_factor = 5.0 

    if state['level'] == 2 and not state['l2_timer_expired']:
        state['time_remaining'] -= dt
        if state['time_remaining'] <= 0:
            state['time_remaining'] = 0
            state['l2_timer_expired'] = True

    MAX_SPEED = 2.5 * lag_factor
    MAX_REVERSE_SPEED = 1.5 * lag_factor
    BOOST_MAX_SPEED = 5.0 * lag_factor
    BOOST_REVERSE_SPEED = 4.0 * lag_factor
    
    ACCELERATION = 0.25 * lag_factor
    BOOST_ACCELERATION = 0.8 * lag_factor
    BRAKE_FORCE = 0.8 * lag_factor
    
    base_friction = 0.85
    FRICTION = math.pow(base_friction, lag_factor)

    TURN_SPEED = 0.5 * lag_factor
    MIN_TURN_SPEED = 0.1 * lag_factor
    
    current_max_speed = BOOST_MAX_SPEED if state['boost'] else MAX_SPEED
    current_acceleration = BOOST_ACCELERATION if state['boost'] else ACCELERATION
    
    if state['accelerating']:
        if state['velocity'] < current_max_speed:
            state['velocity'] += current_acceleration
    
    current_max_reverse = BOOST_REVERSE_SPEED if state['boost'] else MAX_REVERSE_SPEED
    
    if state['braking']:
        if state['velocity'] > 0:
            state['velocity'] -= BRAKE_FORCE
        elif state['velocity'] > -current_max_reverse:
            reverse_accel = (ACCELERATION * 0.6) if not state['boost'] else (BOOST_ACCELERATION * 0.6)
            state['velocity'] -= reverse_accel
    
    if not state['accelerating'] and not state['braking']:
        state['velocity'] *= FRICTION
        if abs(state['velocity']) < 0.1:
            state['velocity'] = 0
    
    turn_effective = abs(state['velocity']) > MIN_TURN_SPEED
    
    if turn_effective:
        turn_multiplier = abs(state['velocity']) / current_max_speed
        turn_direction = 1 if state['velocity'] > 0 else -1
        
        if state['turning_left']:
            state['steer_angle'] = 35
            state['yaw'] += TURN_SPEED * turn_multiplier * turn_direction
            state['velocity'] *= 0.95
        elif state['turning_right']:
            state['steer_angle'] = -35
            state['yaw'] -= TURN_SPEED * turn_multiplier * turn_direction
            state['velocity'] *= 0.95 
        else:
            state['steer_angle'] *= 0.8
    else:
        state['steer_angle'] *= 0.8
    
    if state['velocity'] != 0:
        rad = math.radians(state['yaw'])
        nx = state['pos_x'] + state['velocity'] * math.cos(rad)
        ny = state['pos_y'] + state['velocity'] * math.sin(rad)
        r = int(ny // TILE_SIZE)
        c = int(nx // TILE_SIZE)
        
        if 0 <= r < MAP_ROWS and 0 <= c < MAP_COLS:
            tile = LEVEL_MAP[r][c]
            
            if tile == 1:
                speed = abs(state['velocity'])
                if speed > 0.5:
                    state['clash_count'] += 1
                    state['last_clash_time'] = time.time()
                    
                    if state['shield']:
                        state['shield_bumps'] += 1
                        if state['shield_bumps'] >= 3:
                            state['shield'] = False
                            state['shield_bumps'] = 0
                            print("Shield broken!")
                        else:
                            print(f"Shield hit {state['shield_bumps']}/3")
                    else:
                        damage = speed * 4.0
                        state['life'] -= damage
                        
                        if state['life'] <= 0:
                            state['life'] = 0
                            state['game_over'] = True
                            print("💀 CRASHED! GAME OVER.")
                
                state['velocity'] = 0
            else:
                state['pos_x'] = nx
                state['pos_y'] = ny
                
                if tile == 2:
                    if not state['cheat_active']:
                        if state['shield']:
                            state['shield_bumps'] += 1
                            if state['shield_bumps'] >= 3:
                                state['shield'] = False
                                state['shield_bumps'] = 0
                                state['pos_x'] = 120
                                state['pos_y'] = 120
                                state['velocity'] = 0
                                print("Shield broken! Fell in manhole!")
                            else:
                                LEVEL_MAP[r][c] = 0
                                print(f"Shield absorbed manhole! {state['shield_bumps']}/3")
                        else:
                            state['pos_x'] = 120
                            state['pos_y'] = 120
                            state['velocity'] = 0
                            print("Fell in manhole!")
                        
                elif tile in [3, 4, 5, 6, 7]:  
                    state['items_collected'] += 1
                    LEVEL_MAP[r][c] = 0
                elif tile == 8: 
                    state['compass'] = True
                    LEVEL_MAP[r][c] = 0
                elif tile == 9: 
                    state['shield'] = True
                    state['shield_bumps'] = 0
                    LEVEL_MAP[r][c] = 0
                elif tile == 10: 
                    if state['items_collected'] >= state['l1_total_fruits']:
                        next_level()
                    else:
                        print(f"Locked! Collected {state['items_collected']}/{state['l1_total_fruits']} items.")
                    
                elif tile == 11: 
                    state['items_collected'] += 1
                    state['coins_collected_lvl2'] += 1
                    LEVEL_MAP[r][c] = 0
                elif tile == 12: 
                    state['time_remaining'] += 5
                    LEVEL_MAP[r][c] = 0
                elif tile == 13: 
                    next_level()
                elif tile == 14:
                    state['victory'] = True
                    state['game_over'] = True

        state['wheel_rot'] -= state['velocity'] * 12
    
    glutPostRedisplay()

# Render the game screen
def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glViewport(0, 0, W_WIDTH, W_HEIGHT)
    
    if state['game_over']:
        glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
        gluOrtho2D(0, W_WIDTH, 0, W_HEIGHT)
        glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
        
        if state['victory']:
            glColor3f(1.0, 0.84, 0.0)
            draw_text(W_WIDTH//2 - 200, W_HEIGHT//2 + 50, "Yahoooooo You owned the game!", font=GLUT_BITMAP_TIMES_ROMAN_24)
            
            if state['cheat_mode_unlocked']:
                glColor3f(0.0, 1.0, 0.0)
                draw_text(W_WIDTH//2 - 150, W_HEIGHT//2, "CHEAT MODE ACTIVATED!", font=GLUT_BITMAP_TIMES_ROMAN_24)
                draw_text(W_WIDTH//2 - 180, W_HEIGHT//2 - 40, "All manholes were cleared!")
            else:
                glColor3f(1.0, 1.0, 1.0)
                draw_text(W_WIDTH//2 - 120, W_HEIGHT//2, "You beat the boss level!", font=GLUT_BITMAP_TIMES_ROMAN_24)
        else:
            glColor3f(1, 0, 0)
            draw_text(W_WIDTH//2 - 100, W_HEIGHT//2, "GAME OVER", font=GLUT_BITMAP_TIMES_ROMAN_24)
        
        glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
        glutSwapBuffers()
        return

    setupCamera()
    draw_level()
    draw_tricycle()
    
    boost_text = "BOOST!" if state['boost'] else ""
    if boost_text:
        draw_text(W_WIDTH // 2 - 30, W_HEIGHT - 50, boost_text)
    
    level_text = f"LEVEL {state['level']}"
    if state['level'] == 3: level_text = "BOSS LEVEL"
    draw_text(W_WIDTH // 2 - 40, W_HEIGHT - 25, level_text, font=GLUT_BITMAP_TIMES_ROMAN_24)
    
    if state['level'] == 2:
        minutes = int(state['time_remaining'] // 60)
        seconds = int(state['time_remaining'] % 60)
        time_text = f"TIME: {minutes:02}:{seconds:02}"
        

        if state['l2_timer_expired']:
            glColor3f(1.0, 0.0, 0.0) 
            time_text = "TIME: EXPIRED"
        elif state['time_remaining'] < 30:
            glColor3f(1.0, 0.0, 0.0) 
        else:
            glColor3f(0.0, 0.0, 0.0) 
            
        # Draw text at top-center
        draw_text(W_WIDTH // 2 - 60, W_HEIGHT - 65, time_text, font=GLUT_BITMAP_TIMES_ROMAN_24)

    # Display "Opsss..." Popup
    if time.time() - state['last_clash_time'] < 1.0:
        glColor3f(1.0, 0.5, 0.0)
        draw_text(W_WIDTH//2 - 50, W_HEIGHT//2, "Opsss...", font=GLUT_BITMAP_TIMES_ROMAN_24)

    stats_text = ""
    if state['level'] == 1:
        stats_text = f"Veg: {state['items_collected']}/{state['l1_total_fruits']} | Shield: {'ON' if state['shield'] else 'OFF'} | Life: {int(state['life'])}% | Clash: {state['clash_count']}"
    elif state['level'] == 2:
        coins_needed = state['total_coins_lvl2']
        coins_got = state['coins_collected_lvl2']
        stats_text = f"Coins: {coins_got}/{coins_needed} | Shield: {'ON' if state['shield'] else 'OFF'} | Life: {int(state['life'])}% | Clash: {state['clash_count']}"
    elif state['level'] == 3:
        if state['cheat_mode_unlocked']:
            cheat_status = "CHEAT: ON" if state['cheat_active'] else "CHEAT: OFF (Press C)"
        else:
            cheat_status = "CHEAT: LOCKED"
        stats_text = f"{cheat_status} | Shield: {'ON' if state['shield'] else 'OFF'} | Life: {int(state['life'])}% | Clash: {state['clash_count']}"
        
    draw_text(15, W_HEIGHT - 25, stats_text)
    
    glutSwapBuffers()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(W_WIDTH, W_HEIGHT)
    glutCreateWindow(b"Vanwala Mamas Maze Drifting")
    glEnable(GL_DEPTH_TEST)
    glClearColor(0.53, 0.81, 0.92, 1.0) 
    state['last_time_update'] = time.time() 
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutKeyboardUpFunc(keyboardUpListener)
    glutSpecialFunc(specialKeyListener)
    glutIdleFunc(idle)
    glutMainLoop()

if __name__ == "__main__":
    main()