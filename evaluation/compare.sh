set -e
font=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
for i in 1 2 3;do
 if [ "$i" = 1 ]; then
  vf="[0:v][1:v]hstack,pad=1080:1320:0:180:color=0x14212d,drawtext=fontfile=$font:text='2.0   /   原版':fontsize=30:fontcolor=white:x=38:y=104,drawtext=fontfile=$font:text='2.1   /   差距标尺':fontsize=30:fontcolor=0x6ee9be:x=574:y=104,drawtext=fontfile=$font:text='准点率接近时，差距有多大？':fontsize=36:fontcolor=white:x=(w-tw)/2:y=1204"
 else
  name="节省量累计"; if [ "$i" = 3 ];then name="利润变化桥接";fi
  vf="[0:v]scale=1080:608,pad=1080:660:0:52:color=0x14212d,drawtext=fontfile=$font:text='2.0   /   原版':fontsize=26:fontcolor=white:x=36:y=11[a];[1:v]scale=1080:608,pad=1080:660:0:52:color=0x14212d,drawtext=fontfile=$font:text='2.1   /   $name':fontsize=26:fontcolor=0x6ee9be:x=36:y=11[b];[a][b]vstack"
 fi
 ffmpeg -v error -y -i old/$i.mp4 -i new/$i.mp4 -filter_complex "$vf,setsar=1" -an -c:v libx264 -threads 4 -preset veryfast -pix_fmt yuv420p -crf 16 part$i.mp4
done
printf 'file part1.mp4\nfile part2.mp4\nfile part3.mp4\n'>list.txt
ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy -movflags faststart visual-comparison.mp4
