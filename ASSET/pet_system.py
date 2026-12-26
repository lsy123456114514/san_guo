"""宠物系统 - 获取、升级、出战、被动加成"""

import pygame
import time
import random
import os
import sys
import math

# 添加父目录到Python路径，确保可以正确导入ASSET模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ASSET.game_data import data, save, get_system_font_name, logger, draw_gradient_bg, get_font, open_window, get_active_screen, get_pet_image, get_egg_image
from ASSET.game_main_menu import Button, COLORS, draw_title, Particle

# 全局变量（延迟初始化）
screen = None
clock = None
FONT_MAIN = None
FONT_SMALL = None

class Pet:
    def __init__(self, name="小老鼠", pet_type="普通"):
        self.name = name
        self.type = pet_type  # 宠物类型
        self.age = 0  # 年龄（天）
        self.hunger = 100  # 饥饿度（0-100）
        self.happiness = 100  # 快乐度（0-100）
        self.growth = 0  # 成长值（0-100）
        self.stage = 1  # 成长阶段（1-3）
        self.level = 1  # 宠物等级
        self.experience = 0  # 经验值
        self.max_experience = 100  # 升级所需经验
        self.attributes = {  # 宠物属性
            "attack": 10,  # 攻击力
            "defense": 5,  # 防御力
            "speed": 8,  # 速度
            "luck": 3  # 幸运值
        }
        self.element = random.choice(["火", "水", "土", "风", "雷"])  # 宠物元素属性
        self.is_equipped = False  # 是否上阵
        self.last_feed_time = time.time()
        self.last_growth_time = time.time()
        self.last_happiness_time = time.time()
        self.last_play_time = 0  # 上次玩耍时间（用于冷却）
        self.play_cooldown = 30  # 玩耍冷却时间（秒）
        self.skills = []  # 宠物技能
        self.skill_points = 0  # 技能点
        self.equipment = {  # 宠物装备
            "collar": None,  # 项圈
            "accessory": None,  # 饰品
            "armor": None  # 护甲
        }
    
    def update(self):
        """更新宠物状态"""
        current_time = time.time()
        
        # 每小时减少饥饿度
        if current_time - self.last_feed_time > 3600:
            self.hunger = max(0, self.hunger - 10)
            self.last_feed_time = current_time
        
        # 每24小时增加年龄和成长值
        if current_time - self.last_growth_time > 86400:
            self.age += 1
            self.growth = min(100, self.growth + 20)
            self.last_growth_time = current_time
            
            # 检查是否升级
            if self.growth >= 100:
                self.stage = min(3, self.stage + 1)
                self.growth = 0
        
        # 每30分钟减少快乐度
        if current_time - self.last_happiness_time > 1800:
            self.happiness = max(0, self.happiness - 5)
            self.last_happiness_time = current_time
    
    def feed(self, food_amount=20):
        """喂食宠物"""
        self.hunger = min(100, self.hunger + food_amount)
        self.last_feed_time = time.time()
    
    def play(self, happiness_amount=25):
        """与宠物玩耍"""
        current_time = time.time()
        if current_time - self.last_play_time >= self.play_cooldown:
            self.happiness = min(100, self.happiness + happiness_amount)
            self.last_happiness_time = time.time()
            self.last_play_time = current_time
            # 玩耍获得经验值
            self.add_experience(5)
            return True
        else:
            return False
    
    def add_experience(self, amount):
        """添加经验值"""
        self.experience += amount
        while self.experience >= self.max_experience:
            self.level_up()
    
    def level_up(self):
        """宠物升级"""
        self.level += 1
        self.experience -= self.max_experience
        self.max_experience = int(self.max_experience * 1.5)
        # 升级时提升属性
        for attr in self.attributes:
            self.attributes[attr] += 2
        # 成长值增加
        self.growth = min(100, self.growth + 10)
        # 升级获得技能点
        self.skill_points += 1
        # 检查是否可以进化
        self.check_evolution()
    
    def can_evolve(self):
        """检查宠物是否可以进化"""
        return self.stage == 3 and self.level >= 30

    def evolve(self):
        """宠物进化"""
        if not self.can_evolve():
            return False

        if not hasattr(self, 'evolution_level'):
            self.evolution_level = 1
        else:
            self.evolution_level += 1

        self.level = 1
        self.max_experience = 100

        for attr in self.attributes:
            self.attributes[attr] += 10

        self.growth = 0

        evolution_suffixes = ["", "·进化", "·超进化", "·究极进化"]
        if not hasattr(self, 'original_name'):
            self.original_name = self.name

        if self.evolution_level < len(evolution_suffixes):
            self.name = f"{self.original_name}{evolution_suffixes[self.evolution_level]}"
        else:
            self.name = f"{self.original_name}·{self.evolution_level}阶进化"

        if self.type == "普通":
            self.type = "稀有"
        elif self.type == "稀有":
            self.type = "史诗"
        elif self.type == "史诗":
            self.type = "传说"

        return True

    def check_evolution(self):
        """检查并执行进化"""
        if self.can_evolve():
            self.evolve()
    
    def get_evolution_name(self):
        """获取进化阶段名称"""
        if not hasattr(self, 'evolution_level'):
            return "普通"
        evolution_names = ["普通", "精英", "史诗", "传说觉醒"]
        if self.evolution_level < len(evolution_names):
            return evolution_names[self.evolution_level]
        return f"{self.evolution_level}阶进化"

    def get_stage_name(self):
        """获取成长阶段名称（1-3 阶）"""
        stage_names = {1: "幼年期", 2: "成长期", 3: "成熟期"}
        return stage_names.get(self.stage, f"{self.stage}阶段")
    
    def learn_skill(self, skill_name):
        """学习技能"""
        if self.skill_points > 0:
            # 检查技能是否已学习
            for skill in self.skills:
                if skill['name'] == skill_name:
                    return False
            
            # 技能列表
            skills = {
                "火球术": {"type": "attack", "power": 20, "element": "火", "cooldown": 5},
                "水疗术": {"type": "heal", "power": 15, "element": "水", "cooldown": 8},
                "土墙术": {"type": "defense", "power": 10, "element": "土", "cooldown": 10},
                "风刃术": {"type": "attack", "power": 18, "element": "风", "cooldown": 4},
                "雷击术": {"type": "attack", "power": 25, "element": "雷", "cooldown": 7},
                "速度提升": {"type": "buff", "power": 5, "element": "风", "cooldown": 15},
                "防御强化": {"type": "buff", "power": 8, "element": "土", "cooldown": 12},
                "攻击增幅": {"type": "buff", "power": 10, "element": "火", "cooldown": 10}
            }
            
            if skill_name in skills:
                skill = skills[skill_name]
                self.skills.append({
                    "name": skill_name,
                    "type": skill["type"],
                    "power": skill["power"],
                    "element": skill["element"],
                    "cooldown": skill["cooldown"],
                    "level": 1,
                    "last_used": 0
                })
                self.skill_points -= 1
                return True
        return False
    
    def use_skill(self, skill_name):
        """使用技能"""
        current_time = time.time()
        for skill in self.skills:
            if skill['name'] == skill_name:
                if current_time - skill['last_used'] >= skill['cooldown']:
                    skill['last_used'] = current_time
                    return True
        return False
    
    def upgrade_skill(self, skill_name):
        """升级技能"""
        if self.skill_points > 0:
            for skill in self.skills:
                if skill['name'] == skill_name:
                    skill['level'] += 1
                    skill['power'] += 5
                    self.skill_points -= 1
                    return True
        return False
    
    def equip_item(self, item_type, item):
        """装备物品"""
        if item_type in self.equipment:
            self.equipment[item_type] = item
            # 根据装备类型提升属性
            if item_type == "collar":
                self.attributes["attack"] += 5
            elif item_type == "accessory":
                self.attributes["speed"] += 5
            elif item_type == "armor":
                self.attributes["defense"] += 5
            return True
        return False
    
    def unequip_item(self, item_type):
        """卸下装备"""
        if item_type in self.equipment and self.equipment[item_type]:
            # 恢复属性
            if item_type == "collar":
                self.attributes["attack"] -= 5
            elif item_type == "accessory":
                self.attributes["speed"] -= 5
            elif item_type == "armor":
                self.attributes["defense"] -= 5
            self.equipment[item_type] = None
            return True
        return False
    
    def to_dict(self):
        """转换为字典"""
        return {
            "name": self.name,
            "type": self.type,
            "age": self.age,
            "hunger": self.hunger,
            "happiness": self.happiness,
            "growth": self.growth,
            "stage": self.stage,
            "level": self.level,
            "experience": self.experience,
            "max_experience": self.max_experience,
            "attributes": self.attributes,
            "element": self.element,
            "is_equipped": self.is_equipped,
            "last_feed_time": self.last_feed_time,
            "last_growth_time": self.last_growth_time,
            "last_happiness_time": self.last_happiness_time,
            "last_play_time": self.last_play_time,
            "play_cooldown": self.play_cooldown,
            "evolution_level": getattr(self, 'evolution_level', 0),
            "original_name": getattr(self, 'original_name', self.name),
            "skills": self.skills,
            "skill_points": self.skill_points,
            "equipment": self.equipment
        }
    
    @classmethod
    def from_dict(cls, pet_dict):
        """从字典创建宠物"""
        pet = cls(pet_dict.get("name", "小老鼠"), pet_dict.get("type", "普通"))
        pet.age = pet_dict.get("age", 0)
        pet.hunger = pet_dict.get("hunger", 100)
        pet.happiness = pet_dict.get("happiness", 100)
        pet.growth = pet_dict.get("growth", 0)
        pet.stage = pet_dict.get("stage", 1)
        pet.level = pet_dict.get("level", 1)
        pet.experience = pet_dict.get("experience", 0)
        pet.max_experience = pet_dict.get("max_experience", 100)
        pet.attributes = pet_dict.get("attributes", {"attack": 10, "defense": 5, "speed": 8, "luck": 3})
        pet.element = pet_dict.get("element", random.choice(["火", "水", "土", "风", "雷"]))
        pet.is_equipped = pet_dict.get("is_equipped", False)
        pet.last_feed_time = pet_dict.get("last_feed_time", time.time())
        pet.last_growth_time = pet_dict.get("last_growth_time", time.time())
        pet.last_happiness_time = pet_dict.get("last_happiness_time", time.time())
        pet.last_play_time = pet_dict.get("last_play_time", 0)
        pet.play_cooldown = pet_dict.get("play_cooldown", 30)
        # 进化相关属性
        pet.evolution_level = pet_dict.get("evolution_level", 0)
        pet.original_name = pet_dict.get("original_name", pet.name)
        # 技能和装备相关属性
        pet.skills = pet_dict.get("skills", [])
        pet.skill_points = pet_dict.get("skill_points", 0)
        pet.equipment = pet_dict.get("equipment", {"collar": None, "accessory": None, "armor": None})
        return pet

def init_fonts():
    """初始化字体"""
    global FONT_MAIN, FONT_SMALL
    font_name = get_system_font_name()
    try:
        if font_name:
            FONT_MAIN = pygame.font.SysFont(font_name, 40)
            FONT_SMALL = pygame.font.SysFont(font_name, 28)
        else:
            FONT_MAIN = pygame.font.Font(None, 40)
            FONT_SMALL = pygame.font.Font(None, 28)
    except Exception:
        FONT_MAIN = pygame.font.Font(None, 40)
        FONT_SMALL = pygame.font.Font(None, 28)
    
    # 确保game_main_menu.py中的字体也被初始化
    try:
        import ASSET.game_main_menu
        if ASSET.game_main_menu.FONT_BIG is None:
            if font_name:
                ASSET.game_main_menu.FONT_BIG = pygame.font.SysFont(font_name, 60)
            else:
                ASSET.game_main_menu.FONT_BIG = pygame.font.Font(None, 60)
    except Exception as _e:
        logger.debug("[异常静默] %s: %s", type(_e).__name__, _e)

def draw_pet_status(surface, pet, x, y, width, height):
    """绘制宠物状态面板（按行推进排版，全部内容裁剪在面板内）"""
    panel_rect = pygame.Rect(x, y, width, height)
    panel_surf = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.rect(panel_surf, (30, 30, 55, 180), (0, 0, width, height), border_radius=10)
    surface.blit(panel_surf, (x, y))
    
    # 边框
    pygame.draw.rect(surface, COLORS["accent_gold"], panel_rect, 2, border_radius=10)
    
    pad = 20
    inner_w = width - pad * 2
    cur_y = y + pad
    bottom = y + height - pad
    surface.set_clip(panel_rect)
    
    def blit(font, text, color, at_x=None):
        surf = font.render(text, True, color)
        surface.blit(surf, (x + pad if at_x is None else at_x, cur_y))
        return surf
    
    def advance(extra=4, height=None):
        nonlocal cur_y
        cur_y += (FONT_SMALL.get_height() if height is None else height) + extra
    
    # 名称
    surf = blit(FONT_MAIN, f"{pet.name} ({pet.get_stage_name()})", COLORS["accent_gold"])
    cur_y += surf.get_height() + 2
    # 进化阶段
    surf = blit(FONT_SMALL, f"进化阶段: {pet.get_evolution_name()}", COLORS["accent_gold"])
    cur_y += surf.get_height() + 4
    # 类型/元素
    right_x = x + pad + inner_w // 2
    blit(FONT_SMALL, f"类型: {pet.type}", COLORS["text_white"])
    blit(FONT_SMALL, f"元素: {pet.element}", COLORS["text_white"], right_x)
    advance(4)
    # 年龄/等级（可进化提示放最右列）
    blit(FONT_SMALL, f"年龄: {pet.age} 天", COLORS["text_white"])
    blit(FONT_SMALL, f"等级: {pet.level}", COLORS["text_white"], right_x)
    if pet.can_evolve():
        blit(FONT_SMALL, "可以进化！", COLORS["accent_green"], x + pad + int(inner_w * 0.7))
    advance(8)
    
    def stat_bar(label, percent, color):
        nonlocal cur_y
        surf = FONT_SMALL.render(label, True, COLORS["text_white"])
        surface.blit(surf, (x + pad, cur_y))
        cur_y += surf.get_height() + 4
        pygame.draw.rect(surface, (80, 80, 100), (x + pad, cur_y, inner_w, 18), border_radius=9)
        pygame.draw.rect(surface, color,
                         (x + pad, cur_y, max(0, min(inner_w, int(inner_w * percent))), 18),
                         border_radius=9)
        cur_y += 18 + 8
    
    # 四条状态条
    stat_bar(f"经验值: {pet.experience}/{pet.max_experience}",
             pet.experience / max(1, pet.max_experience), COLORS["accent_purple"])
    stat_bar(f"饥饿度: {pet.hunger}%", pet.hunger / 100, COLORS["accent_green"])
    stat_bar(f"快乐度: {pet.happiness}%", pet.happiness / 100, COLORS["accent_blue"])
    stat_bar(f"成长值: {pet.growth}%", pet.growth / 100, COLORS["accent_gold"])
    
    # 属性（一行四列）+ 技能点
    if cur_y + FONT_SMALL.get_height() <= bottom:
        attr_names = {"attack": "攻击力", "defense": "防御力", "speed": "速度", "luck": "幸运值"}
        col_w = inner_w // 4
        for i, (attr, value) in enumerate(pet.attributes.items()):
            blit(FONT_SMALL, f"{attr_names.get(attr, attr)}: {value}", COLORS["text_white"],
                 x + pad + i * col_w)
        advance(6)
    if cur_y + FONT_SMALL.get_height() <= bottom:
        blit(FONT_SMALL, f"技能点: {pet.skill_points}", COLORS["accent_gold"])
        advance(4)
    
    # 技能（最多 3 个，装不下就停，不许越出面板）
    if cur_y + FONT_SMALL.get_height() <= bottom:
        blit(FONT_SMALL, "技能:", COLORS["accent_gold"])
        advance(2)
        for skill in pet.skills[:3]:
            if cur_y + FONT_SMALL.get_height() > bottom:
                break
            blit(FONT_SMALL, f"{skill['name']} (Lv.{skill['level']})", COLORS["text_white"])
            advance(2)
    
    # 装备
    equipment_types = {"collar": "项圈", "accessory": "饰品", "armor": "护甲"}
    if cur_y + FONT_SMALL.get_height() <= bottom:
        blit(FONT_SMALL, "装备:", COLORS["accent_gold"])
        advance(2)
        for eq_type, eq_name in equipment_types.items():
            if cur_y + FONT_SMALL.get_height() > bottom:
                break
            equipment = pet.equipment.get(eq_type, None)
            text = f"{eq_name}: {equipment}" if equipment else f"{eq_name}: 未装备"
            blit(FONT_SMALL, text, COLORS["text_white"] if equipment else COLORS.get("text_gray", (150, 150, 150)))
            advance(2)
    
    surface.set_clip(None)

def draw_pet_visual(surface, pet, x, y, size):
    """绘制宠物视觉效果 (宠物图片 + 阶段缩放 + 跳跃动作)"""
    # 根据成长阶段绘制不同大小的宠物
    pet_size = int(size * (0.8 + pet.stage * 0.2))
    pet_name = pet.name if hasattr(pet, "name") else (pet.get("name") if isinstance(pet, dict) else None)

    # 优先使用宠物图片 (ASSET/images/pets), 缺图回退手绘
    img = get_pet_image(pet_name, (pet_size, pet_size)) if pet_name else None
    if img is not None:
        stage = getattr(pet, "stage", 1) or 1
        # 动作/步态: 节奏随成长阶段加快的上下跳动
        t = pygame.time.get_ticks() / 1000.0
        hop = abs(math.sin(t * (2.0 + stage * 0.6))) * (2 + stage)
        surface.blit(img, img.get_rect(center=(x, y - int(hop))))
        return

    # 绘制宠物主体
    pygame.draw.circle(surface, (128, 128, 128), (x, y), int(pet_size * 0.4))
    
    # 绘制耳朵
    pygame.draw.circle(surface, (128, 128, 128), (x - int(pet_size * 0.2), y - int(pet_size * 0.2)), int(pet_size * 0.15))
    pygame.draw.circle(surface, (128, 128, 128), (x + int(pet_size * 0.2), y - int(pet_size * 0.2)), int(pet_size * 0.15))
    
    # 绘制眼睛
    pygame.draw.circle(surface, (255, 255, 255), (x - int(pet_size * 0.15), y), int(pet_size * 0.08))
    pygame.draw.circle(surface, (255, 255, 255), (x + int(pet_size * 0.15), y), int(pet_size * 0.08))
    pygame.draw.circle(surface, (0, 0, 0), (x - int(pet_size * 0.15), y), int(pet_size * 0.04))
    pygame.draw.circle(surface, (0, 0, 0), (x + int(pet_size * 0.15), y), int(pet_size * 0.04))
    
    # 绘制鼻子
    pygame.draw.circle(surface, (255, 0, 0), (x, y + int(pet_size * 0.1)), int(pet_size * 0.05))
    
    # 绘制胡须
    for i in range(3):
        angle = -0.5 + i * 0.25
        length = pet_size * 0.2
        pygame.draw.line(surface, (0, 0, 0), (x, y + int(pet_size * 0.1)), 
                       (x + int(length * math.cos(angle)), y + int(pet_size * 0.1) + int(length * math.sin(angle))), 2)
        pygame.draw.line(surface, (0, 0, 0), (x, y + int(pet_size * 0.1)), 
                       (x - int(length * math.cos(angle)), y + int(pet_size * 0.1) + int(length * math.sin(angle))), 2)

def play_with_pet():
    """带宠物玩小游戏"""
    # 这里可以实现一个简单的小游戏
    # 暂时返回一些食物作为奖励
    food_reward = random.randint(1, 3)
    return food_reward

def pet_menu():
    """宠物菜单"""
    global screen
    
    # 确保字体初始化
    if FONT_MAIN is None or FONT_SMALL is None:
        init_fonts()
    
    # 保存原始屏幕
    original_screen = screen
    
    # 创建宠物系统专用屏幕
    pet_screen = open_window()
    screen = pet_screen
    
    # 更新game_main_menu模块的屏幕引用
    import ASSET.game_main_menu
    ASSET.game_main_menu.screen = pet_screen
    
    screen_width, screen_height = pet_screen.get_size()
    
    # 确保宠物数据存在
    if 'pet' not in data:
        data['pet'] = Pet().to_dict()
        save()
    
    # 确保宠物仓库存在
    if 'pet_warehouse' not in data:
        data['pet_warehouse'] = []
        save()
    
    # 确保各种宠物蛋存在
    pet_egg_types = ["pet_eggs", "rare_pet_eggs", "epic_pet_eggs", "legendary_pet_eggs"]
    for egg_type in pet_egg_types:
        if egg_type not in data['resources']:
            data['resources'][egg_type] = 0
            save()
    
    # 确保孵化队列存在
    if 'hatch_queue' not in data:
        data['hatch_queue'] = []
        save()
    
    # 确保宠物食物存在
    if 'pet_food' not in data['resources']:
        data['resources']['pet_food'] = 0
        save()
    
    pet = Pet.from_dict(data['pet'])
    
    # 装饰粒子
    particles = []
    
    running = True
    menu_sig = None  # 按钮签名：分辨率没变就不重建
    while running:
        # 获取当前屏幕大小
        screen_width = screen.get_width()
        screen_height = screen.get_height()
        
        # 按钮设置
        button_width = min(150, screen_width * 0.25)
        button_height = min(50, screen_height * 0.07)
        button_spacing = min(15, screen_height * 0.025)
        
        # 更新宠物状态
        pet.update()
        
        # 检查孵化队列
        current_time = time.time()
        completed_hatches = []
        for i, hatch_item in enumerate(data['hatch_queue']):
            if current_time - hatch_item['hatch_start_time'] >= hatch_item['hatch_time']:
                # 孵化完成，添加到宠物仓库
                data['pet_warehouse'].append(hatch_item['pet'])
                completed_hatches.append(i)
        
        # 移除已完成的孵化
        for i in reversed(completed_hatches):
            data['hatch_queue'].pop(i)
        
        if completed_hatches:
            save()
        
        # 渐变背景
        draw_gradient_bg(screen, COLORS["bg_dark"], COLORS["bg_light"])
        
        # 装饰粒子
        if random.random() < 0.1:
            particles.append(Particle(
                random.randint(0, screen_width),
                random.randint(0, screen_height),
                COLORS["accent_gold"], 0.5, 2, 100
            ))
        
        for p in particles[:]:
            p.update()
            p.draw(screen)
        
        # 标题
        draw_title(screen, "宠物系统", screen_height * 0.12, screen_width)
        
        # 绘制宠物视觉效果
        pet_x = screen_width // 4
        pet_y = screen_height // 2
        draw_pet_visual(screen, pet, pet_x, pet_y, 150)
        
        # 绘制宠物状态面板（面板加高，容纳全部状态行）
        status_x = screen_width // 2
        status_y = screen_height // 2 - 300
        draw_pet_status(screen, pet, status_x, status_y, 560, 650)
        
        # 绘制资源数量（排在左半区宠物下方，一行排不下就自动降字号）
        resources_y = int(screen_height * 0.75)
        left_cx = screen_width // 4
        resource_line = "    ".join([
            f"宠物食物: {data['resources'].get('pet_food', 0)}",
            f"宠物蛋: {data['resources'].get('pet_eggs', 0)}",
            f"稀有宠物蛋: {data['resources'].get('rare_pet_eggs', 0)}",
            f"史诗宠物蛋: {data['resources'].get('epic_pet_eggs', 0)}",
            f"传说宠物蛋: {data['resources'].get('legendary_pet_eggs', 0)}",
        ])
        res_size = FONT_SMALL.get_height()
        while res_size > 14:
            res_font = get_font(res_size)
            if res_font.size(resource_line)[0] <= screen_width // 2 - 40:
                break
            res_size -= 2
        res_font = get_font(res_size)
        res_surf = res_font.render(resource_line, True, COLORS["text_white"])
        screen.blit(res_surf, (left_cx - res_surf.get_width() // 2, resources_y))
        
        # 绘制孵化队列（左半区，逐行推进，行数多了往下排但不进按钮行）
        if data['hatch_queue']:
            hatch_y = resources_y + 40
            hatch_title = FONT_SMALL.render("孵化中:", True, COLORS["accent_gold"])
            screen.blit(hatch_title, (left_cx - hatch_title.get_width() // 2, hatch_y))
            
            current_time = time.time()
            max_rows = max(0, int((screen_height - 90 - (hatch_y + 34)) // 50))
            for i, hatch_item in enumerate(data['hatch_queue'][:max_rows]):
                pet_info = hatch_item['pet']
                elapsed_time = current_time - hatch_item['hatch_start_time']
                progress = min(1.0, elapsed_time / hatch_item['hatch_time'])
                
                # 计算剩余时间
                remaining_time = max(0, hatch_item['hatch_time'] - elapsed_time)
                minutes = int(remaining_time // 60)
                seconds = int(remaining_time % 60)
                time_text = f"剩余: {minutes}分{seconds}秒"
                
                # 绘制孵化进度条
                hatch_x = left_cx - 200
                hatch_item_y = hatch_y + 34 + i * 50
                progress_width = 400
                
                pygame.draw.rect(screen, (80, 80, 100), (hatch_x, hatch_item_y, progress_width, 20), border_radius=10)
                pygame.draw.rect(screen, COLORS["accent_green"], (hatch_x, hatch_item_y, progress_width * progress, 20), border_radius=10)
                
                # 绘制宠物信息
                pet_name = pet_info['name']
                pet_type = pet_info['type']
                pet_text = FONT_SMALL.render(f"{pet_name} ({pet_type})", True, COLORS["text_white"])
                time_text_surf = FONT_SMALL.render(time_text, True, COLORS["text_white"])
                
                screen.blit(pet_text, (hatch_x, hatch_item_y - 25))
                screen.blit(time_text_surf, (hatch_x + progress_width - time_text_surf.get_width(), hatch_item_y - 25))

                # 孵化蛋图片 (按品级对应)
                egg_key = {"普通": "pet_eggs", "稀有": "rare_pet_eggs",
                           "史诗": "epic_pet_eggs", "传说": "legendary_pet_eggs"}.get(pet_type)
                egg_img = get_egg_image(egg_key, (34, 34)) if egg_key else None
                if egg_img is not None:
                    screen.blit(egg_img, egg_img.get_rect(
                        midleft=(hatch_x - 42, hatch_item_y + 10)))
        
        # 创建按钮（只在分辨率变化时重建 — 每帧重建会重置 hover 动画）。
        # 6 个按钮排成一行放在屏幕底部，返回按钮不再另起一行掉出屏幕
        n_buttons = 6
        row_width = int(n_buttons * button_width + (n_buttons - 1) * button_spacing)
        row_x = int((screen_width - row_width) // 2)
        button_y = int(screen_height - button_height - 20)
        sig = (screen_width, screen_height, int(button_width), int(button_height), int(button_spacing))
        if sig != menu_sig:
            menu_sig = sig
            cols = [row_x + i * (button_width + button_spacing) for i in range(n_buttons)]
            feed_button = Button("喂食", cols[0], button_y, button_width, button_height, FONT_SMALL)
            play_button = Button("玩耍", cols[1], button_y, button_width, button_height, FONT_SMALL)
            hatch_button = Button("孵化", cols[2], button_y, button_width, button_height, FONT_SMALL)
            warehouse_button = Button("宠物仓库", cols[3], button_y, button_width, button_height, FONT_SMALL)
            evolve_button = Button("进化", cols[4], button_y, button_width, button_height, FONT_SMALL, normal_color=COLORS["accent_purple"])
            back_button = Button("返回", cols[5], button_y, button_width, button_height, FONT_SMALL, normal_color=(100, 100, 150))
        
        # 处理鼠标
        mouse_pos = pygame.mouse.get_pos()
        feed_button.check_hover(mouse_pos)
        play_button.check_hover(mouse_pos)
        hatch_button.check_hover(mouse_pos)
        warehouse_button.check_hover(mouse_pos)
        evolve_button.check_hover(mouse_pos)
        back_button.check_hover(mouse_pos)
        
        # 绘制按钮
        feed_button.draw(screen)
        play_button.draw(screen)
        hatch_button.draw(screen)
        warehouse_button.draw(screen)
        evolve_button.draw(screen)
        back_button.draw(screen)
        
        pygame.display.flip()
        
        # 处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save()
                return
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if feed_button.rect.collidepoint(event.pos):
                    # 喂食宠物
                    if data['resources'].get('pet_food', 0) > 0:
                        pet.feed()
                        data['resources']['pet_food'] -= 1
                        data['pet'] = pet.to_dict()
                        save()
                    elif data['resources'].get('金元宝', 0) >= 10:
                        # 用金元宝购买食物并喂食
                        pet.feed()
                        data['resources']['金元宝'] -= 10
                        data['pet'] = pet.to_dict()
                        save()
                elif play_button.rect.collidepoint(event.pos):
                    # 带宠物玩小游戏
                    if pet.play():
                        food_reward = play_with_pet()
                        data['resources']['pet_food'] = data['resources'].get('pet_food', 0) + food_reward
                        data['pet'] = pet.to_dict()
                        save()
                elif hatch_button.rect.collidepoint(event.pos):
                    # 打开孵化选择界面
                    selected_egg = hatch_selection_menu()
                    
                    if selected_egg:
                        egg_key, pet_type, hatch_time = selected_egg
                        
                        # 减少宠物蛋数量
                        data['resources'][egg_key] = data['resources'].get(egg_key, 0) - 1
                        
                        # 随机生成宠物名称
                        pet_names = ["小老鼠", "小猫", "小狗", "小兔子", "小鸟"]
                        pet_name = random.choice(pet_names)
                        # 创建新宠物
                        new_pet = Pet(pet_name, pet_type)
                        # 根据宠物类型设置初始属性
                        if pet_type == "稀有":
                            for attr in new_pet.attributes:
                                new_pet.attributes[attr] += 5
                        elif pet_type == "史诗":
                            for attr in new_pet.attributes:
                                new_pet.attributes[attr] += 10
                        elif pet_type == "传说":
                            for attr in new_pet.attributes:
                                new_pet.attributes[attr] += 15
                        # 添加到孵化队列
                        hatch_item = {
                            "pet": new_pet.to_dict(),
                            "hatch_start_time": time.time(),
                            "hatch_time": hatch_time
                        }
                        data['hatch_queue'].append(hatch_item)
                        save()
                elif warehouse_button.rect.collidepoint(event.pos):
                    # 打开宠物仓库
                    pet_warehouse_menu()
                elif evolve_button.rect.collidepoint(event.pos):
                    # 进化宠物
                    if pet.can_evolve():
                        if pet.evolve():
                            data['pet'] = pet.to_dict()
                            save()
                    else:
                        # 显示进化条件不满足的提示
                        pass
                elif back_button.rect.collidepoint(event.pos):
                    # 保存宠物数据
                    data['pet'] = pet.to_dict()
                    save()
                    running = False
        
        clock.tick(60)
    
    # 恢复原始屏幕
    screen = original_screen
    import ASSET.game_main_menu
    ASSET.game_main_menu.screen = original_screen
    pygame.display.set_mode(original_screen.get_size())

def hatch_selection_menu():
    """孵化选择界面 - 让用户选择要孵化哪个宠物蛋"""
    
    # 装饰粒子
    particles = []
    
    # 定义可用的宠物蛋
    egg_types = [
        ("pet_eggs", "普通宠物蛋", "普通", 300, COLORS["text_white"]),
        ("rare_pet_eggs", "稀有宠物蛋", "稀有", 600, COLORS["accent_blue"]),
        ("epic_pet_eggs", "史诗宠物蛋", "史诗", 1800, COLORS["accent_purple"]),
        ("legendary_pet_eggs", "传说宠物蛋", "传说", 3600, COLORS["accent_gold"])
    ]
    
    running = True
    selected_egg = None
    egg_buttons = []
    egg_sig = None  # 按钮签名：文本/位置/分辨率没变就不重建
    
    while running:
        # 获取当前屏幕大小
        screen_width = screen.get_width()
        screen_height = screen.get_height()
        
        # 按钮设置
        button_width = min(250, screen_width * 0.4)
        button_height = min(60, screen_height * 0.08)
        button_spacing = min(20, screen_height * 0.03)
        
        # 渐变背景
        draw_gradient_bg(screen, COLORS["bg_dark"], COLORS["bg_light"])
        
        # 装饰粒子
        if random.random() < 0.1:
            particles.append(Particle(
                random.randint(0, screen_width),
                random.randint(0, screen_height),
                COLORS["accent_gold"], 0.5, 2, 100
            ))
        
        for p in particles[:]:
            p.update()
            p.draw(screen)
        
        # 标题
        draw_title(screen, "选择要孵化的宠物蛋", screen_height * 0.12, screen_width)
        
        # 绘制可用的宠物蛋（先算规格，签名变化才重建按钮）
        start_y = screen_height * 0.25
        
        egg_specs = []
        for i, (egg_key, egg_name, pet_type, hatch_time, color) in enumerate(egg_types):
            egg_count = data['resources'].get(egg_key, 0)
            
            # 计算按钮位置
            btn_x = screen_width // 2 - button_width // 2
            btn_y = start_y + i * (button_height + button_spacing)
            
            if egg_count > 0:
                btn_text = f"{egg_name} (拥有: {egg_count})"
                btn_color = color
            else:
                btn_text = f"{egg_name} (未拥有)"
                btn_color = (100, 100, 100)
            
            egg_specs.append((egg_key, pet_type, hatch_time, egg_count > 0,
                              btn_text, btn_color, btn_x, btn_y))
        
        sig = (tuple((t, c, x, y) for _k, _p, _h, _a, t, c, x, y in egg_specs),
               screen_width, screen_height)
        if sig != egg_sig:
            egg_sig = sig
            egg_buttons = [
                (Button(text, x, y, button_width, button_height, FONT_SMALL,
                        normal_color=col, hover_color=col),
                 key, ptype, hatch_t, has)
                for key, ptype, hatch_t, has, text, col, x, y in egg_specs
            ]
            back_button = Button("返回", screen_width // 2 - button_width // 2, 
                                screen_height * 0.85, button_width, button_height, 
                                FONT_SMALL, normal_color=(100, 100, 150))
        
        # 检查悬停和绘制
        mouse_pos = pygame.mouse.get_pos()
        for egg_button, egg_key, _p, _h, _a in egg_buttons:
            egg_button.check_hover(mouse_pos)
            egg_button.draw(screen)
            # 蛋图片 (按钮左侧)
            egg_img = get_egg_image(egg_key, (egg_button.rect.height - 12,
                                              egg_button.rect.height - 12))
            if egg_img is not None:
                screen.blit(egg_img, egg_img.get_rect(
                    midleft=(egg_button.rect.x + 8, egg_button.rect.centery)))
        
        # 返回按钮
        back_button.check_hover(mouse_pos)
        back_button.draw(screen)
        
        pygame.display.flip()
        
        # 处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save()
                return None
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = pygame.mouse.get_pos()
                
                # 处理宠物蛋按钮点击
                for egg_button, egg_key, pet_type, hatch_time, has_egg in egg_buttons:
                    if egg_button.rect.collidepoint(mouse_pos):
                        if has_egg:
                            selected_egg = (egg_key, pet_type, hatch_time)
                            running = False
                        break
                
                # 处理返回按钮
                if back_button.rect.collidepoint(mouse_pos):
                    return None
        
        clock.tick(60)
    
    return selected_egg

def pet_warehouse_menu():
    """宠物仓库菜单"""
    
    # 确保宠物仓库存在
    if 'pet_warehouse' not in data:
        data['pet_warehouse'] = []
        save()
    
    # 装饰粒子
    particles = []
    
    running = True
    # 按钮只在上阵状态/仓库列表/分辨率变化时重建 — 每帧重建会重置 hover 动画
    pet_buttons = []
    back_button = None
    wh_sig = None
    while running:
        # 获取当前屏幕大小
        screen_width = screen.get_width()
        screen_height = screen.get_height()
        
        # 按钮设置
        button_width = min(200, screen_width * 0.3)
        button_height = min(50, screen_height * 0.07)
        
        # 渐变背景
        draw_gradient_bg(screen, COLORS["bg_dark"], COLORS["bg_light"])
        
        # 装饰粒子
        if random.random() < 0.1:
            particles.append(Particle(
                random.randint(0, screen_width),
                random.randint(0, screen_height),
                COLORS["accent_gold"], 0.5, 2, 100
            ))
        
        for p in particles[:]:
            p.update()
            p.draw(screen)
        
        # 标题
        draw_title(screen, "宠物仓库", screen_height * 0.12, screen_width)
        
        # 绘制宠物列表（先画卡片，按钮按签名重建）
        warehouse_y = screen_height * 0.2
        
        equip_specs = []
        for i, pet_dict in enumerate(data['pet_warehouse']):
            pet = Pet.from_dict(pet_dict)
            pet_x = screen_width // 2 - 300
            pet_y = warehouse_y + i * 80
            
            # 绘制宠物卡片
            card_rect = pygame.Rect(pet_x, pet_y, 600, 70)
            pygame.draw.rect(screen, (30, 30, 55, 180), card_rect, border_radius=10)
            pygame.draw.rect(screen, COLORS["accent_gold"], card_rect, 2, border_radius=10)
            
            # 宠物信息 (左侧宠物图片 + 文字右移)
            pet_img = get_pet_image(pet.name, (54, 54))
            if pet_img is not None:
                screen.blit(pet_img, (pet_x + 8, pet_y + 8))
            name_text = FONT_MAIN.render(f"{pet.name} ({pet.type})", True, COLORS["accent_gold"])
            level_text = FONT_SMALL.render(f"等级: {pet.level}", True, COLORS["text_white"])
            status_text = FONT_SMALL.render(f"状态: {'已上阵' if pet.is_equipped else '未上阵'}", True, COLORS["text_white"])
            
            screen.blit(name_text, (pet_x + 74, pet_y + 10))
            screen.blit(level_text, (pet_x + 74, pet_y + 40))
            screen.blit(status_text, (pet_x + 204, pet_y + 40))
            
            # 上阵/下阵按钮规格
            equip_specs.append(("下阵" if pet.is_equipped else "上阵",
                                pet_x + 450, pet_y + 10, i))
        
        sig = (tuple(equip_specs), screen_width, screen_height)
        if sig != wh_sig:
            wh_sig = sig
            pet_buttons = [
                (Button(text, x, y, 120, 50, FONT_SMALL), i)
                for text, x, y, i in equip_specs
            ]
            back_button = Button("返回", screen_width // 2 - button_width // 2, screen_height * 0.9, button_width, button_height, FONT_SMALL, normal_color=(100, 100, 150))
        
        # 上阵/下阵按钮
        mouse_pos = pygame.mouse.get_pos()
        for equip_button, _i in pet_buttons:
            equip_button.check_hover(mouse_pos)
            equip_button.draw(screen)
        
        # 空仓库提示
        if not data['pet_warehouse']:
            empty_text = FONT_MAIN.render("宠物仓库为空，快去孵化宠物吧！", True, COLORS["text_white"])
            screen.blit(empty_text, (screen_width // 2 - empty_text.get_width() // 2, screen_height // 2))
        
        # 返回按钮
        back_button.check_hover(mouse_pos)
        back_button.draw(screen)
        
        pygame.display.flip()
        
        # 处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save()
                return
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # 处理宠物按钮点击
                for equip_button, pet_index in pet_buttons:
                    if equip_button.rect.collidepoint(event.pos):
                        # 切换宠物上阵状态
                        pet_dict = data['pet_warehouse'][pet_index]
                        pet_dict['is_equipped'] = not pet_dict['is_equipped']
                        save()
                        break
                
                # 处理返回按钮
                if back_button.rect.collidepoint(event.pos):
                    running = False
        
        clock.tick(60)

def main():
    """宠物系统主函数"""
    global screen, clock
    
    # 确保pygame初始化
    if not pygame.get_init():
        pygame.init()
    
    # 确保屏幕和时钟初始化（不能用 `if screen is None`：上一轮遗留的
    # surface 可能已被 safe_exit/重建窗口作废，必须取当前活动的 screen）
    screen = get_active_screen()
    if clock is None:
        clock = pygame.time.Clock()
    
    # 初始化字体
    init_fonts()
    
    # 运行宠物菜单
    pet_menu()

# 导入必要的模块

if __name__ == '__main__':
    main()
