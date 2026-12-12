"""Rebuild the OFL signage subset from upstream Noto Sans CJK Bold TTC with fontTools."""
from fontTools import subset
from fontTools.ttLib import TTFont
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
target=ROOT/'assets/fonts/CampusNotice.otf'
ref=TTFont(target)
chars=set(ref.getBestCmap())|set(map(ord,'热烈庆祝成都工业学院建校110周年！长虹会堂允明楼学生食堂文澄德五行政甲工天致远居圖書館毅九洲湖陳毅紀念園郫都校区实验室办公楼图书馆陈毅纪念园玉带桥湖心亭成都工业学院手脑并用学做合一弘毅石塑像校训餐厅运动场体育馆东肆西肆生活服务中心中信大道二段一号产教融合共享创新创业服务宣传栏青年志愿社团组织公告栏学术讲座校园安全提示机动车非停车处文明树木请勿草坪保管学生会体育活动年春夏秋冬百十科校友路广场第零三四六七八南北楼站启智爱求是笃行阅览阅览室年级学院工学成都工業學院成工院欢迎您·，。、：！'))
# Yibin library floor directory, visible at 00:13 in Y30.
chars.update(map(ord,'图书馆楼层索引书库自助借还处咨询处存包处电子阅览室期刊新办公区自然科学社会科学二线1234567-FCDTU'))
source=TTFont(sys.argv[1],fontNumber=2)
assert chars<=source.getBestCmap().keys()
opts=subset.Options()
opts.layout_features=[]
opts.name_IDs=['*']
sub=subset.Subsetter(opts)
sub.populate(unicodes=chars)
sub.subset(source)
source['name']=ref['name']
top=source['CFF '].cff
top.fontNames=['CampusNoticeSC-Bold']
top[0].FamilyName='Campus Notice SC'
top[0].FullName='Campus Notice SC Bold'
source.save(target)
print(len(TTFont(target).getBestCmap()),'codepoints')
