/*
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件提供中文拼音转换工具，用于自动生成项目存储路径。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
*/

/**
 * 简化的中文拼音映射表，包含常用汉字的拼音首字母
 */
const pinyinMap = {
  '一': 'yi', '二': 'er', '三': 'san', '四': 'si', '五': 'wu', '六': 'liu', '七': 'qi', '八': 'ba', '九': 'jiu', '十': 'shi',
  '的': 'de', '是': 'shi', '在': 'zai', '有': 'you', '个': 'ge', '人': 'ren', '这': 'zhe', '中': 'zhong', '大': 'da', '为': 'wei',
  '上': 'shang', '不': 'bu', '与': 'yu', '也': 'ye', '要': 'yao', '我': 'wo', '时': 'shi', '来': 'lai', '用': 'yong', '们': 'men',
  '生': 'sheng', '到': 'dao', '作': 'zuo', '地': 'di', '于': 'yu', '出': 'chu', '就': 'jiu', '分': 'fen', '对': 'dui', '成': 'cheng',
  '会': 'hui', '可': 'ke', '主': 'zhu', '发': 'fa', '年': 'nian', '动': 'dong', '同': 'tong', '工': 'gong', '也': 'ye', '能': 'neng',
  '下': 'xia', '过': 'guo', '子': 'zi', '说': 'shuo', '产': 'chan', '种': 'zhong', '面': 'mian', '而': 'er', '方': 'fang', '后': 'hou',
  '多': 'duo', '定': 'ding', '行': 'xing', '学': 'xue', '法': 'fa', '所': 'suo', '民': 'min', '得': 'de', '经': 'jing', '十': 'shi',
  '三': 'san', '之': 'zhi', '进': 'jin', '着': 'zhe', '等': 'deng', '部': 'bu', '度': 'du', '家': 'jia', '电': 'dian', '力': 'li',
  '里': 'li', '如': 'ru', '水': 'shui', '化': 'hua', '高': 'gao', '自': 'zi', '二': 'er', '理': 'li', '起': 'qi', '小': 'xiao',
  '物': 'wu', '现': 'xian', '实': 'shi', '加': 'jia', '量': 'liang', '都': 'dou', '两': 'liang', '体': 'ti', '制': 'zhi', '机': 'ji',
  '当': 'dang', '使': 'shi', '点': 'dian', '从': 'cong', '业': 'ye', '本': 'ben', '去': 'qu', '把': 'ba', '性': 'xing', '好': 'hao',
  '应': 'ying', '开': 'kai', '它': 'ta', '合': 'he', '还': 'hai', '因': 'yin', '由': 'you', '其': 'qi', '些': 'xie', '然': 'ran',
  '前': 'qian', '外': 'wai', '天': 'tian', '政': 'zheng', '四': 'si', '日': 'ri', '那': 'na', '社': 'she', '义': 'yi', '事': 'shi',
  '平': 'ping', '形': 'xing', '相': 'xiang', '全': 'quan', '表': 'biao', '间': 'jian', '样': 'yang', '与': 'yu', '关': 'guan', '各': 'ge',
  '重': 'zhong', '新': 'xin', '线': 'xian', '内': 'nei', '数': 'shu', '正': 'zheng', '心': 'xin', '反': 'fan', '你': 'ni', '明': 'ming',
  '看': 'kan', '原': 'yuan', '又': 'you', '么': 'me', '利': 'li', '比': 'bi', '或': 'huo', '但': 'dan', '质': 'zhi', '气': 'qi',
  '第': 'di', '向': 'xiang', '道': 'dao', '命': 'ming', '此': 'ci', '变': 'bian', '条': 'tiao', '只': 'zhi', '没': 'mei', '结': 'jie',
  '解': 'jie', '问': 'wen', '意': 'yi', '建': 'jian', '月': 'yue', '公': 'gong', '无': 'wu', '系': 'xi', '军': 'jun', '很': 'hen',
  '情': 'qing', '者': 'zhe', '最': 'zui', '立': 'li', '代': 'dai', '想': 'xiang', '已': 'yi', '通': 'tong', '并': 'bing', '提': 'ti',
  '直': 'zhi', '题': 'ti', '党': 'dang', '程': 'cheng', '展': 'zhan', '五': 'wu', '果': 'guo', '料': 'liao', '象': 'xiang', '员': 'yuan',
  '革': 'ge', '位': 'wei', '入': 'ru', '常': 'chang', '文': 'wen', '总': 'zong', '次': 'ci', '品': 'pin', '式': 'shi', '活': 'huo',
  '设': 'she', '及': 'ji', '管': 'guan', '特': 'te', '件': 'jian', '长': 'chang', '求': 'qiu', '老': 'lao', '头': 'tou', '基': 'ji',
  '资': 'zi', '边': 'bian', '流': 'liu', '路': 'lu', '级': 'ji', '少': 'shao', '图': 'tu', '山': 'shan', '统': 'tong', '接': 'jie',
  '知': 'zhi', '较': 'jiao', '将': 'jiang', '组': 'zu', '见': 'jian', '计': 'ji', '别': 'bie', '她': 'ta', '手': 'shou', '角': 'jiao',
  '期': 'qi', '根': 'gen', '论': 'lun', '运': 'yun', '农': 'nong', '指': 'zhi', '几': 'ji', '九': 'jiu', '区': 'qu', '强': 'qiang',
  '放': 'fang', '决': 'jue', '西': 'xi', '被': 'bei', '干': 'gan', '做': 'zuo', '必': 'bi', '战': 'zhan', '先': 'xian', '回': 'hui',
  '则': 'ze', '任': 'ren', '取': 'qu', '据': 'ju', '处': 'chu', '队': 'dui', '南': 'nan', '给': 'gei', '色': 'se', '光': 'guang',
  '门': 'men', '即': 'ji', '保': 'bao', '治': 'zhi', '北': 'bei', '造': 'zao', '百': 'bai', '规': 'gui', '热': 're', '领': 'ling',
  '七': 'qi', '海': 'hai', '口': 'kou', '东': 'dong', '导': 'dao', '器': 'qi', '压': 'ya', '志': 'zhi', '世': 'shi', '金': 'jin',
  '增': 'zeng', '争': 'zheng', '济': 'ji', '阶': 'jie', '油': 'you', '思': 'si', '术': 'shu', '极': 'ji', '交': 'jiao', '受': 'shou',
  '联': 'lian', '什': 'shen', '认': 'ren', '六': 'liu', '共': 'gong', '权': 'quan', '收': 'shou', '证': 'zheng', '改': 'gai', '清': 'qing',
  '美': 'mei', '再': 'zai', '采': 'cai', '转': 'zhuan', '更': 'geng', '单': 'dan', '风': 'feng', '切': 'qie', '打': 'da', '白': 'bai',
  '教': 'jiao', '速': 'su', '花': 'hua', '带': 'dai', '安': 'an', '场': 'chang', '身': 'shen', '车': 'che', '例': 'li', '真': 'zhen',
  '务': 'wu', '具': 'ju', '万': 'wan', '每': 'mei', '目': 'mu', '至': 'zhi', '达': 'da', '走': 'zou', '积': 'ji', '示': 'shi',
  '议': 'yi', '声': 'sheng', '报': 'bao', '斗': 'dou', '完': 'wan', '类': 'lei', '八': 'ba', '离': 'li', '华': 'hua', '名': 'ming',
  '确': 'que', '才': 'cai', '科': 'ke', '张': 'zhang', '信': 'xin', '马': 'ma', '节': 'jie', '话': 'hua', '米': 'mi', '整': 'zheng',
  '空': 'kong', '元': 'yuan', '况': 'kuang', '今': 'jin', '集': 'ji', '温': 'wen', '传': 'chuan', '土': 'tu', '许': 'xu', '步': 'bu',
  '群': 'qun', '广': 'guang', '石': 'shi', '记': 'ji', '需': 'xu', '段': 'duan', '研': 'yan', '界': 'jie', '拉': 'la', '林': 'lin',
  '律': 'lv', '叫': 'jiao', '且': 'qie', '究': 'jiu', '观': 'guan', '越': 'yue', '织': 'zhi', '装': 'zhuang', '影': 'ying', '算': 'suan',
  '低': 'di', '持': 'chi', '音': 'yin', '众': 'zhong', '书': 'shu', '布': 'bu', '复': 'fu', '容': 'rong', '儿': 'er', '须': 'xu',
  '际': 'ji', '商': 'shang', '非': 'fei', '验': 'yan', '连': 'lian', '断': 'duan', '深': 'shen', '难': 'nan', '近': 'jin', '矿': 'kuang',
  '千': 'qian', '周': 'zhou', '委': 'wei', '素': 'su', '技': 'ji', '备': 'bei', '半': 'ban', '办': 'ban', '青': 'qing', '省': 'sheng',
  '列': 'lie', '习': 'xi', '响': 'xiang', '约': 'yue', '支': 'zhi', '般': 'ban', '史': 'shi', '感': 'gan', '劳': 'lao', '便': 'bian',
  '团': 'tuan', '往': 'wang', '酸': 'suan', '历': 'li', '市': 'shi', '克': 'ke', '何': 'he', '除': 'chu', '消': 'xiao', '构': 'gou',
  '府': 'fu', '称': 'cheng', '太': 'tai', '准': 'zhun', '精': 'jing', '值': 'zhi', '号': 'hao', '率': 'lv', '族': 'zu', '维': 'wei',
  '划': 'hua', '选': 'xuan', '标': 'biao', '写': 'xie', '存': 'cun', '候': 'hou', '毛': 'mao', '亲': 'qin', '快': 'kuai', '效': 'xiao',
  '斯': 'si', '院': 'yuan', '查': 'cha', '江': 'jiang', '型': 'xing', '眼': 'yan', '王': 'wang', '按': 'an', '格': 'ge', '养': 'yang',
  '易': 'yi', '置': 'zhi', '派': 'pai', '层': 'ceng', '片': 'pian', '始': 'shi', '却': 'que', '专': 'zhuan', '状': 'zhuang', '育': 'yu',
  '厂': 'chang', '京': 'jing', '识': 'shi', '适': 'shi', '属': 'shu', '圆': 'yuan', '包': 'bao', '火': 'huo', '住': 'zhu', '调': 'tiao',
  '满': 'man', '县': 'xian', '局': 'ju', '照': 'zhao', '参': 'can', '红': 'hong', '细': 'xi', '引': 'yin', '听': 'ting', '该': 'gai',
  '铁': 'tie', '价': 'jia', '严': 'yan', '龙': 'long', '飞': 'fei', '基': 'ji', '应': 'ying', '留': 'liu', '鼠': 'shu', '牛': 'niu',
  '虎': 'hu', '兔': 'tu', '蛇': 'she', '马': 'ma', '羊': 'yang', '猴': 'hou', '鸡': 'ji', '狗': 'gou', '猪': 'zhu'
};

/**
 * 将中文字符转换为拼音
 * @param {string} chinese - 中文字符串
 * @param {boolean} firstLetterOnly - 是否只返回首字母，默认false
 * @returns {string} 转换后的拼音字符串
 */
export function convertToPinyin(chinese, firstLetterOnly = false) {
  if (!chinese || typeof chinese !== 'string') {
    return '';
  }

  let result = '';
  
  for (let char of chinese) {
    // 如果是中文字符，查找拼音映射
    if (pinyinMap[char]) {
      const pinyin = pinyinMap[char];
      result += firstLetterOnly ? pinyin.charAt(0) : pinyin;
    }
    // 如果是英文或数字，直接添加
    else if (/[a-zA-Z0-9]/.test(char)) {
      result += char.toLowerCase();
    }
    // 其他字符忽略
  }
  
  return result;
}

/**
 * 生成项目存储路径
 * @param {string} projectName - 项目名称
 * @returns {string} 生成的存储路径
 */
export function generateStorageName(projectName) {
  if (!projectName || typeof projectName !== 'string') {
    return '';
  }

  // 转换为拼音，只取首字母
  const pinyinName = convertToPinyin(projectName, true);
  
  // 获取当前日期，格式为YYYYMMDD
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  const dateStr = `${year}${month}${day}`;
  
  // 组合拼音和日期
  const storageName = `${pinyinName}${dateStr}`;
  
  // 确保结果只包含字母和数字
  return storageName.replace(/[^a-zA-Z0-9]/g, '');
}

/**
 * 验证存储路径格式
 * @param {string} storageName - 存储路径
 * @returns {boolean} 是否符合格式要求
 */
export function validateStorageName(storageName) {
  if (!storageName || typeof storageName !== 'string') {
    return false;
  }
  
  // 只允许英文字母和数字
  return /^[a-zA-Z0-9]+$/.test(storageName);
}

/**
 * 扩展拼音映射表（可以根据需要添加更多汉字）
 * @param {Object} additionalMappings - 额外的拼音映射
 */
export function extendPinyinMap(additionalMappings) {
  Object.assign(pinyinMap, additionalMappings);
}
