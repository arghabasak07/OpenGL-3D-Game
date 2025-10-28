from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time
import sys

PI = 3.14159265358979323846
GRID_SIZE = 30
TREE_COUNT = 15
TREE_HEIGHT_MIN = 4
TREE_HEIGHT_MAX = 7

blocks_cut = 0
game_over = False
bullets = []
enemies = []
spawn_timer = 0

player_pos = [GRID_SIZE//2, 1, GRID_SIZE//2]
player_angle = 0.0
player_look_x = 0.0
player_look_z = -1.0
player_pitch = 0.0
player_view = 0
player_look_y = 0.0

last_mouse_x = 0
last_mouse_y = 0
mouse_sensitivity = 0.1
crosshair_size = 10
crosshair_thickness = 2
mouse_locked = True
target_block = None

world = None

colors = {
    0: (0.0, 0.0, 0.0),
    1: (0.4, 0.8, 0.1),
    2: (0.55, 0.27, 0.07),
    3: (0.0, 0.8, 0.0),
}

highlight_color_multiplier = 1.3

light_ambient = [0.5, 0.5, 0.5, 1.0]
light_diffuse = [1.0, 1.0, 1.0, 1.0]
light_position = [GRID_SIZE/2, 15.0, GRID_SIZE/2, 1.0]

window_width = 1200
window_height = 800

class Bullet:
    def __init__(self, pos_x, pos_y, pos_z, dir_x, dir_y, dir_z):
        self.pos_x = pos_x
        self.pos_y = pos_y
        self.pos_z = pos_z
        self.dir_x = dir_x
        self.dir_y = dir_y
        self.dir_z = dir_z
        self.speed = 0.35
        self.lifetime = 100

    def move(self):
        steps = 3
        for _ in range(steps):
            self.pos_x += (self.dir_x * self.speed) / steps
            self.pos_y += (self.dir_y * self.speed) / steps
            self.pos_z += (self.dir_z * self.speed) / steps
        self.lifetime -= 1

class Enemy:
    def __init__(self):
        self.reset()

    def reset(self):
        angle = random.uniform(0, 2 * PI)
        radius = GRID_SIZE * 0.8
        player_x, _, player_z = player_pos
        self.pos_x = player_x + radius * math.cos(angle)
        self.pos_y = 1
        self.pos_z = player_z + radius * math.sin(angle)
        self.pos_x = max(1, min(self.pos_x, GRID_SIZE-2))
        self.pos_z = max(1, min(self.pos_z, GRID_SIZE-2))
        self.size = 0.7
        self.growing = True
        self.speed = 0.018 + random.uniform(0, 0.012)

    def approach_player(self):
        dx = player_pos[0] - self.pos_x
        dz = player_pos[2] - self.pos_z
        distance = math.sqrt(dx*dx + dz*dz)
        if distance > 0.5:
            self.pos_x += dx / distance * self.speed
            self.pos_z += dz / distance * self.speed
        if self.growing:
            self.size += 0.005
            if self.size >= 0.8:
                self.growing = False
        else:
            self.size -= 0.005
            if self.size <= 0.6:
                self.growing = True
        ix, iy, iz = int(self.pos_x), int(self.pos_y), int(self.pos_z)
        if iy > 0 and (iy >= GRID_SIZE or world[ix][iy-1][iz] == 0):
            self.pos_y -= 0.1
        if self.pos_y < 1:
            self.pos_y = 1

def init_world():
    global world
    world = [[[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            world[x][0][z] = 1
    for _ in range(TREE_COUNT):
        tree_x = random.randint(3, GRID_SIZE - 4)
        tree_z = random.randint(3, GRID_SIZE - 4)
        tree_height = random.randint(TREE_HEIGHT_MIN, TREE_HEIGHT_MAX)
        for y in range(1, tree_height):
            world[tree_x][y][tree_z] = 2
        for lx in range(-2, 3):
            for ly in range(0, 3):
                for lz in range(-2, 3):
                    leaf_x = tree_x + lx
                    leaf_y = tree_height + ly - 1
                    leaf_z = tree_z + lz
                    if (0 <= leaf_x < GRID_SIZE and
                        0 <= leaf_y < GRID_SIZE and
                        0 <= leaf_z < GRID_SIZE and
                            not (lx == 0 and lz == 0 and ly < 1)):
                        dist = abs(lx) + abs(lz) + abs(ly)
                        if dist <= 3 or random.random() < 0.3:
                            world[leaf_x][leaf_y][leaf_z] = 3

def draw_world():
    global target_block
    target_block = None
    ray_cast()
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                block_type = world[x][y][z]
                if block_type > 0:
                    is_targeted = target_block is not None and (
                        x, y, z) == target_block
                    draw_block(x, y, z, block_type, is_targeted)

def draw_block(x, y, z, block_type, is_targeted):
    if block_type == 0:
        return
    r, g, b = colors[block_type]
    if is_targeted and block_type in [2, 3]:
        r = min(r * highlight_color_multiplier, 1.0)
        g = min(g * highlight_color_multiplier, 1.0)
        b = min(b * highlight_color_multiplier, 1.0)
    glPushMatrix()
    glColor3f(r, g, b)
    glTranslatef(x, y, z)
    glutSolidCube(0.95)
    glColor3f(0, 0, 0)
    glutWireCube(1.0)
    glPopMatrix()

def ray_cast():
    global target_block
    ray_start = [player_pos[0], player_pos[1] + 0.5, player_pos[2]]
    ray_dir = [
        player_look_x,
        player_look_y,
        player_look_z
    ]
    length = math.sqrt(ray_dir[0]**2 + ray_dir[1]**2 + ray_dir[2]**2)
    ray_dir = [ray_dir[0]/length, ray_dir[1]/length, ray_dir[2]/length]
    max_dist = 5.0
    step_size = 0.1
    dist = 0.0
    while dist < max_dist:
        pos_x = ray_start[0] + ray_dir[0] * dist
        pos_y = ray_start[1] + ray_dir[1] * dist
        pos_z = ray_start[2] + ray_dir[2] * dist
        block_x = int(pos_x)
        block_y = int(pos_y)
        block_z = int(pos_z)
        if (0 <= block_x < GRID_SIZE and
            0 <= block_y < GRID_SIZE and
            0 <= block_z < GRID_SIZE):
            if world[block_x][block_y][block_z] > 0:
                target_block = (block_x, block_y, block_z)
                return
        dist += step_size

def setup_lighting():
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glLightfv(GL_LIGHT0, GL_AMBIENT, light_ambient)
    glLightfv(GL_LIGHT0, GL_DIFFUSE, light_diffuse)
    glLightfv(GL_LIGHT0, GL_POSITION, light_position)
    glEnable(GL_NORMALIZE)
    glShadeModel(GL_SMOOTH)

def display_hud():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, window_width, window_height, 0)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_LIGHTING)
    glColor3f(1.0, 1.0, 0.0)
    if game_over:
        text = "GAME OVER! Press 'R' to restart"
        text_width = 0
        for c in text:
            text_width += glutBitmapWidth(GLUT_BITMAP_HELVETICA_18, ord(c))
        glRasterPos2i((window_width - text_width) // 2, window_height // 2)
        for c in text:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
    text = f"Bullets Available: {blocks_cut}"
    glRasterPos2i(10, 30)
    for c in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
    text = f"Active Bullets: {len(bullets)}  Enemies: {len(enemies)}"
    glRasterPos2i(10, 60)
    for c in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
    text = f"View Mode: {'First Person' if player_view == 1 else 'Third Person' if player_view == 0 else 'Top-Down'}"
    glRasterPos2i(10, 90)
    for c in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
    controls = "Controls: W,A,S,D to move | Left-click to break | SPACE to fire | C or Right-click for view"
    glRasterPos2i(10, window_height - 20)
    for c in controls:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(c))
    glEnable(GL_LIGHTING)
    glColor3f(1.0, 1.0, 1.0)
    glLineWidth(crosshair_thickness)
    glBegin(GL_LINES)
    glVertex2i(window_width // 2 - crosshair_size, window_height // 2)
    glVertex2i(window_width // 2 + crosshair_size, window_height // 2)
    glVertex2i(window_width // 2, window_height // 2 - crosshair_size)
    glVertex2i(window_width // 2, window_height // 2 + crosshair_size)
    glEnd()
    glEnable(GL_LIGHTING)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def render_scene():
    global bullets, enemies, game_over, blocks_cut
    if game_over:
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        display_hud()
        glutSwapBuffers()
        return
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    setup_lighting()
    if player_view == 2:
        cam_x = player_pos[0]
        cam_y = player_pos[1] + 20
        cam_z = player_pos[2]
        look_x = player_pos[0]
        look_y = player_pos[1]
        look_z = player_pos[2]
        gluLookAt(
            cam_x, cam_y, cam_z,
            look_x, look_y, look_z,
            0.0, 0.0, -1.0
        )
    elif player_view == 1:
        eye_x = player_pos[0]
        eye_y = player_pos[1] + 0.5
        eye_z = player_pos[2]
        look_x = eye_x + player_look_x
        look_y = eye_y + player_look_y
        look_z = eye_z + player_look_z
        gluLookAt(
            eye_x, eye_y, eye_z,
            look_x, look_y, look_z,
            0.0, 1.0, 0.0
        )
    else:
        cam_dist = 4.0
        cam_height = 2.0
        cam_x = player_pos[0] - player_look_x * cam_dist
        cam_y = player_pos[1] + cam_height
        cam_z = player_pos[2] - player_look_z * cam_dist
        look_x = player_pos[0]
        look_y = player_pos[1] + 0.5
        look_z = player_pos[2]
        gluLookAt(
            cam_x, cam_y, cam_z,
            look_x, look_y, look_z,
            0.0, 1.0, 0.0
        )
    spawn_enemies()
    draw_world()
    for enemy in enemies:
        enemy.approach_player()
        draw_enemy(enemy)
        dx = enemy.pos_x - player_pos[0]
        dz = enemy.pos_z - player_pos[2]
        dy = enemy.pos_y - player_pos[1]
        distance = math.sqrt(dx*dx + dz*dz + dy*dy)
        if distance < enemy.size + 0.5:
            game_over = True
    new_bullets = []
    for bullet in bullets:
        bullet.move()
        if (bullet.lifetime > 0 and
            0 <= int(bullet.pos_x) < GRID_SIZE and
            0 <= bullet.pos_y < GRID_SIZE and
            0 <= int(bullet.pos_z) < GRID_SIZE):
            hit_enemy = False
            for enemy in enemies:
                dx = enemy.pos_x - bullet.pos_x
                dz = enemy.pos_z - bullet.pos_z
                dy = enemy.pos_y - bullet.pos_y
                if math.sqrt(dx*dx + dz*dz + dy*dy) < enemy.size:
                    enemy.reset()
                    hit_enemy = True
                    break
            if hit_enemy:
                continue
            block_x = int(bullet.pos_x)
            block_y = int(bullet.pos_y)
            block_z = int(bullet.pos_z)
            if (0 <= block_x < GRID_SIZE and
                0 <= block_y < GRID_SIZE and
                0 <= block_z < GRID_SIZE and
                world[block_x][block_y][block_z] in [2, 3]):
                blocks_cut += 1
                world[block_x][block_y][block_z] = 0
            else:
                draw_bullet(bullet)
                new_bullets.append(bullet)
    bullets = new_bullets
    display_hud()
    glutSwapBuffers()

def resize_window(width, height):
    global window_width, window_height
    if height == 0:
        height = 1
    window_width = width
    window_height = height
    ratio = width / height
    glViewport(0, 0, width, height)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(45, ratio, 0.1, 100)
    glMatrixMode(GL_MODELVIEW)

def toggle_mouse_lock(key, x, y):
    global mouse_locked
    if key == b'\t':
        mouse_locked = not mouse_locked
        if mouse_locked:
            glutSetCursor(GLUT_CURSOR_NONE)
        else:
            glutSetCursor(GLUT_CURSOR_INHERIT)

def fire_bullet():
    global blocks_cut
    available_bullets = max(10, blocks_cut)
    if available_bullets > 0:
        bullet_x = player_pos[0]
        bullet_y = player_pos[1] + 0.5
        bullet_z = player_pos[2]
        dir_x = player_look_x
        dir_y = player_look_y
        dir_z = player_look_z
        length = math.sqrt(dir_x**2 + dir_y**2 + dir_z**2)
        if length == 0:
            dir_x, dir_y, dir_z = 0, 0, -1
        else:
            dir_x /= length
            dir_y /= length
            dir_z /= length
        bullets.append(Bullet(bullet_x, bullet_y, bullet_z, dir_x, dir_y, dir_z))
        if blocks_cut > 0:
            blocks_cut -= 1

def keyboard_input(key, x, y):
    global player_pos, player_angle, player_look_x, player_look_z, player_view, blocks_cut, mouse_locked, game_over, enemies, bullets
    if isinstance(key, bytes):
        key = key.decode('utf-8')
    if game_over and (key == 'r' or key == 'R'):
        game_over = False
        blocks_cut = 0
        enemies = []
        bullets = []
        player_pos = [GRID_SIZE//2, 1, GRID_SIZE//2]
        return
    if game_over:
        return
    move_speed = 0.5
    if key == chr(27):
        sys.exit()
    if key == '\t':
        mouse_locked = not mouse_locked
        if mouse_locked:
            glutSetCursor(GLUT_CURSOR_NONE)
        else:
            glutSetCursor(GLUT_CURSOR_INHERIT)
    if key == 'c' or key == 'C':
        player_view = (player_view + 1) % 3
    if key == 'w' or key == 'W':
        new_x = player_pos[0] + player_look_x * move_speed
        new_z = player_pos[2] + player_look_z * move_speed
        if check_valid_position(new_x, player_pos[1], new_z):
            player_pos[0] = new_x
            player_pos[2] = new_z
            handle_gravity()
    elif key == 's' or key == 'S':
        new_x = player_pos[0] - player_look_x * move_speed
        new_z = player_pos[2] - player_look_z * move_speed
        if check_valid_position(new_x, player_pos[1], new_z):
            player_pos[0] = new_x
            player_pos[2] = new_z
            handle_gravity()
    elif key == 'a' or key == 'A':
        strafe_x = -player_look_z * move_speed
        strafe_z = player_look_x * move_speed
        new_x = player_pos[0] + strafe_x
        new_z = player_pos[2] + strafe_z
        if check_valid_position(new_x, player_pos[1], new_z):
            player_pos[0] = new_x
            player_pos[2] = new_z
            handle_gravity()
    elif key == 'd' or key == 'D':
        strafe_x = player_look_z * move_speed
        strafe_z = -player_look_x * move_speed
        new_x = player_pos[0] + strafe_x
        new_z = player_pos[2] + strafe_z
        if check_valid_position(new_x, player_pos[1], new_z):
            player_pos[0] = new_x
            player_pos[2] = new_z
            handle_gravity()
    elif key == ' ':
        fire_bullet()
        if world[int(player_pos[0])][int(player_pos[1]) - 1][int(player_pos[2])] != 0:
            player_pos[1] += 1
        elif target_block is not None:
            target_x, target_y, target_z = target_block
            if world[target_x][target_y][target_z] in [2, 3]:
                blocks_cut += 1
                world[target_x][target_y][target_z] = 0
    glutPostRedisplay()

def check_valid_position(x, y, z):
    ix, iy, iz = int(x), int(y), int(z)
    if not (0 <= ix < GRID_SIZE and 0 <= iy < GRID_SIZE and 0 <= iz < GRID_SIZE):
        return False
    if world[ix][iy][iz] != 0:
        return False
    if iy + 1 < GRID_SIZE and world[ix][iy+1][iz] != 0:
        return False
    return True

def handle_gravity():
    ix, iy, iz = int(player_pos[0]), int(player_pos[1]), int(player_pos[2])
    if iy <= 1:
        player_pos[1] = 1
        return
    if iy > 0 and world[ix][iy-1][iz] == 0:
        player_pos[1] -= 1

def mouse_button(button, state, x, y):
    global blocks_cut, player_view
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        if target_block is not None:
            target_x, target_y, target_z = target_block
            if world[target_x][target_y][target_z] in [2, 3]:
                blocks_cut += 1
                world[target_x][target_y][target_z] = 0
            glutPostRedisplay()
    elif button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        player_view = (player_view + 1) % 3
        glutPostRedisplay()

def mouse_motion(x, y):
    global last_mouse_x, last_mouse_y, player_angle, player_pitch, player_look_x, player_look_z, player_look_y
    if not mouse_locked:
        return
    center_x = window_width // 2
    center_y = window_height // 2
    if x == center_x and y == center_y:
        return
    dx = x - center_x
    dy = y - center_y
    sensitivity = 0.07
    player_angle += dx * sensitivity
    player_angle = player_angle % 360
    player_pitch -= dy * sensitivity
    max_pitch = 89.9
    min_pitch = -89.9
    player_pitch = max(min_pitch, min(max_pitch, player_pitch))
    pitch_rad = math.radians(player_pitch)
    angle_rad = math.radians(player_angle)
    player_look_x = math.cos(pitch_rad) * math.sin(angle_rad)
    player_look_y = math.sin(pitch_rad)
    player_look_z = -math.cos(pitch_rad) * math.cos(angle_rad)
    glutWarpPointer(center_x, center_y)
    glutPostRedisplay()

def draw_bullet(bullet):
    glPushMatrix()
    glTranslatef(bullet.pos_x, bullet.pos_y, bullet.pos_z)
    glScalef(0.12, 0.12, 0.12)
    glColor3f(1.0, 0.0, 0.0)
    glutSolidCube(1.0)
    glPopMatrix()

def draw_enemy(enemy):
    glPushMatrix()
    glTranslatef(enemy.pos_x, enemy.pos_y, enemy.pos_z)
    glColor3f(0.9, 0.1, 0.1)
    glutSolidSphere(enemy.size, 20, 20)
    glTranslatef(0, enemy.size * 1.2, 0)
    glColor3f(0.1, 0.1, 0.1)
    glutSolidSphere(enemy.size * 0.7, 20, 20)
    glPopMatrix()

def spawn_enemies():
    global spawn_timer, enemies
    spawn_timer += 1
    if spawn_timer >= 300 and len(enemies) < 4:
        enemies.append(Enemy())
        spawn_timer = 0

def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(window_width, window_height)
    glutInitWindowPosition(100, 100)
    glutCreateWindow(b"OpenGL Game with OpenGL")
    glutDisplayFunc(render_scene)
    glutReshapeFunc(resize_window)
    glutKeyboardFunc(keyboard_input)
    glutPassiveMotionFunc(mouse_motion)
    glutMouseFunc(mouse_button)
    init_opengl()
    init_world()
    glutWarpPointer(window_width // 2, window_height // 2)
    glutMainLoop()

def init_opengl():
    glClearColor(0.5, 0.7, 1.0, 1.0)
    glEnable(GL_DEPTH_TEST)
    setup_lighting()
    if mouse_locked:
        glutSetCursor(GLUT_CURSOR_NONE)

if __name__ == "__main__":
    main()
