import re


NAMES = (
    'auto', 'idle', 'nod', 'shake', 'think', 'emphasis', 'left', 'right', 'bow',
    'wave', 'point_left', 'point_right', 'point_up', 'thumb', 'palms', 'stop',
    'cheers', 'side_smile', 'smile', 'bounce', 'question_tilt', 'agree', 'compare',
    'welcome', 'bye',
)

LABELS = (
    '自动编排', '上下起伏', '全身点头示意', '左右摆动纠正', '整体倾斜思考', '轻微推近强调',
    '整体左倾', '整体右倾', '下沉致谢', '挥手问好', '指向画面左侧', '指向画面右侧',
    '举指提醒', '点赞认可', '摊手介绍', '伸掌喊停', '握拳加油',
    '侧头微笑', '微笑回应', '轻微弹跳', '侧头提问', '连续赞同', '两手比较', '张手欢迎', '挥手告别',
)

_CUES = (
    ('bye', ('再见', '告别', '下次见', '回头见', '拜拜', '祝好', 'bye', 'goodbye', 'farewell', 'see you')),
    ('welcome', ('欢迎', '欢迎来到', '欢迎使用', '欢迎加入', '欢迎大家', 'welcome', 'welcome to', 'welcome aboard')),
    ('wave', ('挥手', '挥挥手', '跟大家打招呼', '挥手问好', '哈喽', '大家好', '早上好', '晚上好', 'hello', 'hi there', 'hey everyone', 'wave hello', 'wave hi', 'give a wave')),
    ('bow', ('谢谢', '感谢', '多谢', '致谢', '辛苦了', '抱歉', '对不起', '感谢观看', '谢谢收看', 'thank you', 'thanks', 'sorry')),
    ('compare', ('对比', '比较', '相比', '两者', '区别', '差异', '不同之处', '二者之间', '一方面', '另一方面', 'compare', 'comparison', 'difference', 'versus', 'between the two', 'on the one hand')),
    ('point_left', ('指向左边', '指向左侧', '指左边', '指左侧', '指向左', '指向画面左', '指画面左', '指出左边', '指示左侧', '点击左边', '左边的按钮', '左侧的按钮', 'point to the left', 'point left', 'left button')),
    ('point_right', ('指向右边', '指向右侧', '指右边', '指右侧', '指向右', '指向画面右', '指画面右', '指出右边', '指示右侧', '点击右边', '右边的按钮', '右侧的按钮', 'point to the right', 'point right', 'right button')),
    ('point_up', ('举手提醒', '举指提醒', '提醒', '看上方', '看上面', '上方的按钮', '上面的按钮', '指向上面', '指向上方', 'point up', 'look above', 'above this', 'top of the screen', 'reminder')),
    ('stop', ('暂停', '停止', '停下', '停一下', '稍等', '等等', '先别', '不要继续', '到此为止', '打住', 'hold on', 'stop', 'pause', 'wait a moment')),
    ('question_tilt', ('疑问', '怎么回事', '什么情况', '奇怪', '想不通', '不明白', '弄不清', '一头雾水', '困惑不解', '疑惑', '看不懂', 'that is odd', "what's going on", 'confused', 'puzzled', 'makes no sense')),
    ('bounce', ('哇', '没想到', '没有想到', '竟然', '居然', '出乎意料', '令人惊讶', '太意外', '不可思议', 'wow', 'surprise', 'surprising', 'surprised', 'astonished', 'what a surprise', 'i did not expect')),
    ('shake', ('不是', '不对', '不正确', '不行', '不能', '不要', '不可以', '没有', '没法', '错误', '失败', '拒绝', '绝不', '禁止', '摇头', "don't", "can't", 'cannot', 'wrong', 'failed', 'never')),
    ('cheers', ('加油', '冲呀', '冲啊', '打气', '一起努力', '努力吧', '干杯', 'cheer up', 'cheer on', 'you can do it', "let's go", 'keep it up', 'go team')),
    ('thumb', ('点赞', '点个赞', '很棒', '真棒', '太棒', '不错', '优秀', '做得好', '赞一个', 'good job', 'great job', 'well done', 'thumbs up', 'excellent')),
    ('agree', ('完全正确', '完全同意', '完全赞同', '非常赞同', '说得对', '说的对', '深表赞同', '非常同意', '完全没错', 'absolutely right', 'totally agree', 'i agree', 'exactly right')),
    ('palms', ('介绍一下', '为大家介绍', '来介绍', '接下来介绍', '简单介绍', '功能介绍', '展示给大家', '一起来看看', '下面来看', 'introduce', 'let me show you', 'let us look at')),
    ('side_smile', ('侧头微笑', '轻轻一笑', '带笑侧头', 'side smile', 'gentle side smile')),
    ('smile', ('太好了', '好开心', '开心极了', '开心', '真高兴', '微笑', '笑一笑', '令人愉快', '很幸福', 'smile', 'smiling', 'great news', 'so happy', 'delighted', 'wonderful')),
    ('nod', ('好的', '好啦', '没错', '正确', '确认', '完成', '成功', '同意', '确实', '可以', '准备好了', 'yes', 'correct', 'confirmed', 'done', 'sure', 'exactly')),
    ('left', ('左边', '左侧', '向左', '往左', '靠左', '左移', '左转', 'to the left', 'move left', 'shift left', 'left side', 'left lean', 'lean left', 'tilt to the left')),
    ('right', ('右边', '右侧', '向右', '往右', '靠右', '右移', '右转', 'to the right', 'move right', 'shift right', 'right side', 'right lean', 'lean right', 'tilt to the right')),
    ('think', ('为什么', '怎么', '如何', '要不要', '是否', '哪一个', '哪种', '选择', '考虑', '想想', '思考', '疑问', '问题', '怎么办', '或许', '可能', 'wonder', 'why', 'how do', 'which', 'consider', 'maybe', 'perhaps')),
    ('emphasis', ('重点', '注意', '记住', '关键', '尤其', '一定', '必须', '重要', '首先', '然后', '只要', '点击', '按下', '直接', '马上', 'important', 'key point', 'remember', 'must', 'first', 'click', 'press', 'make sure')),
)


def choose(text):
    normalized = re.sub(r'\s+', ' ', str(text)).casefold()
    for name, cues in _CUES:
        for cue in cues:
            if (re.search(r'(?<![a-z])' + re.escape(cue) + r'(?![a-z])', normalized)
                    if cue.isascii() else cue in normalized):
                return name
    return 'idle'
