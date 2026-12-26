# 素材出处与署名 (CREDITS)

本项目的图片素材来自以下开源/公有领域来源。游戏代码本身使用 MIT 许可（见 `LICENSE`）。

## 武将头像（`ASSET/images/heroes/`）

12 位武将头像取自 **Wikimedia Commons / 维基百科条目配图**，全部为**公有领域（Public Domain）**的中国古代绘画与版画，经 `ASSET/media/build_hero_portraits.py` 裁剪为 256×256 圆角头像：

| 武将 | 画作 |
| --- | --- |
| 关羽 | 明《三才图会》关云长像（木刻线描） |
| 张飞 | 清 南薰殿历代名臣像·张飞画像（彩绘） |
| 诸葛亮 | 明 张风《诸葛亮像》卷 |
| 赵云 / 曹操 / 吕布 / 貂蝉 / 黄忠 / 马超 / 周瑜 / 华佗 / 刘备 | 维基百科相应词条的历代人物画像（古画，公有领域） |

> 公有领域作品无需授权；此处列出仅为说明出处。原始下载与处理脚本见 `ASSET/media/`。

## 宠物形象（`ASSET/images/pets/`）

| 文件 | 物种 | 来源 | 许可 |
| --- | --- | --- | --- |
| `cat.png` / `dog.png` / `rabbit.png` / `mouse.png` | 小猫 / 小狗 / 小兔子 / 小老鼠 | OpenGameArt — [Animals pack](https://opengameart.org/content/animals-pack) by **AhNinniah** | **CC BY 3.0**（需署名） |
| `bird.png` | 小鸟 | [Kenney — Animal Pack Remastered](https://kenney.nl/assets/animal-pack-remastered) | **CC0**（无需署名） |

由 `ASSET/media/build_pet_assets.py` 等比缩放至 128×128 透明底。

## 宠物蛋（`ASSET/images/eggs/`）

- 来源：OpenGameArt — [Dragon/Monster eggs](https://opengameart.org/content/dragonmonster-eggs) by **fadesta**，基于 [Egg Item Sprite](https://opengameart.org/content/egg-item-sprite) by **GoopyBus**
- 许可：**CC0 / 公有领域**
- 原始为蓝/绿/红三色 64×64 三帧蛋；`build_pet_assets.py` 取闭合帧并按品级重新上色生成 普通(绿)/稀有(蓝)/史诗(红)/传说(金) 四色。

## 其他

- 字体、音效等其他资源的出处见 `ASSET/fonts`、`ASSET/sounds` 及 README 中的相关说明。
- 若你是上述 CC-BY 素材的作者且希望调整署名方式，请开 Issue 联系。

## 复现素材构建

```bash
python ASSET/media/build_hero_portraits.py   # 武将头像
python ASSET/media/build_pet_assets.py       # 宠物 + 宠物蛋
```

（原始下载文件存放在 `ASSET/media/incoming/`，已被 `.gitignore` 排除。）
