"""Submission filters for Open ML Competitions and NietzSci only."""
import re


PRACTICE = re.compile(
    r"练习赛|练习榜|训练赛|赛后评测|课程作业|课程任务|教学赛|入门练习|"
    r"\b(?:practice|tutorial|course|homework|classroom assignment|getting started)\b|"
    r"\bplayground\b|what['’]s up, docs\?", re.I,
)
TECHNICAL = re.compile(
    r"(?:视频|图像|音频|音乐|语音|影像)(?:理解|检索|识别|检测|分割|分类|修复|增强|分析|编码|压缩|重建)|"
    r"目标检测|动作识别|医学影像|语音转写|多模态理解|(?:电影|短视频|音乐|视频|图像|音频)(?:推荐|检索|去噪|跟踪|预测|质量评估)|"
    r"(?:video|image|audio|music|speech) (?:understanding|classification|recognition|analysis|"
    r"segmentation|detection|retrieval|tracking|captioning|restoration)|object detection", re.I,
)
ART = re.compile(
    r"影视|短片|短视频|短剧|漫剧|微电影|电影节|动画|动漫|漫画|绘画|插画|海报|摄影|文创|"
    r"配乐|作曲|歌曲|写歌|音乐节|音乐视频|音乐创作|声音艺术|征文|小说|预告片|试播集|"
    r"创意设计|平面设计|时尚设计|工业设计|设计大奖|设计新锐奖|品牌\s*IP|数字角色|"
    r"影像(?:创作|节|大赛)|(?:图像|图片|视频|影像|音乐|美术|绘图|艺术|广告)\s*(?:创意|设计|创作|挑战|大赛|赛|征集|作品)|"
    r"互动内容创作|(?:视频|音乐|美术|绘图|艺术|动画)节|电影制作|海报设计|艺术设计|艺术创作|视觉设计|"
    r"(?:AIGC|AI)\s*(?:创作大赛|作品大赛|创作联赛|创意大赛|绘画|艺术)|"
    r"做剧大赛|AIMV|广告影片|视频广告|原创视频|创意视频|"
    r"\b(?:film(?:making)?|cinema|animation|illustration|photography|songwriting|"
    r"video (?:fest(?:ival)?|creation|production|editing|contest)|music video|"
    r"(?:art|poster|graphic design|music|painting) (?:contest|competition|awards?|challenge|festival)|game jam)\b|"
    r"(?:做|制作|提交|创作|拍摄|生成).{0,14}(?:视频|大片|3D 成品|有声书|小游戏|原创.{0,10}游戏|能玩的游戏)|"
    r"做游戏、|游戏创作|数字造梦", re.I,
)


def excluded(name: str, task: str = "", reward: str = "") -> bool:
    if reward.lower() in {"knowledge", "practice", "kudos"} or PRACTICE.search(name):
        return True
    text = f"{name} {task}"
    if TECHNICAL.search(text):
        return False
    return bool(ART.search(text))
