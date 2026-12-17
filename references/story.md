# 分镜与验收
入口读取 UTF-8 JSON，参考 subskills/motionfx/specs/quarterly.json。设 size 为偶数宽高，fps 为帧率，clips 按顺序，每镜有 type、dur（秒）。audio 默认 true，false 禁用合成音轨。画面渲染使用独立临时目录，忽略旧 frames_dir 与 audio_out。外部脚本里 narration 缺少 sub 时作为字幕，文本本身不会变成语音。以整条预混音轨作为 --vo 输入。

## chart
- values 为 1 到 8 个有限数值，labels 与它一一对应，title 包含口径和单位，source 简短注明来源。请将大数字先换算到合理单位，避免堆叠长标签。decimals 可补尾零，不允许损失精度。零轴固定在取值域内，全零不绘制虚假柱高。focus 为从 0 开始的索引，compare 为被比较项索引，显示 focus 减 compare；delta_unit 控制差值单位。默认浅色编辑版，旧版的扫光、推镜、固定坐标和末柱脉冲已停用。colors 可给 BGR 三元组列表，无高亮时生效。
- events 按镜内秒数 at 升序，每次可改 sub、title、focus、compare。变化保持到下一次同字段事件，改 focus 会重置 compare。focus 设 null 取消高亮。字幕最多两行，自动缩放，若过密则拆镜或加字幕事件。竖版 4 项起自动使用横条，超过 6 项建议拆镜，标题和来源从简。
- 正式交付前逐个核对显示的值、正负、单位、标签与字幕。用静音回放检查读数是否有足够时间。预览用较低分辨率，改变画幅后再看一次。非图表特效需单独检查构图。
- 镜头类型还包括 text3d、glitch、panel、cards、counter、wipe、typing、kenburns、demo_click、white_card、white_text、scan_text、slam_text、photo_band、white_number。counter 为整数倒计时，精确小数优先 chart。素材路径可填绝对路径。批量和校验默认检查镜长至少 0.6 秒，主字幕最多 48 字，密集字幕还会在渲染时检查。
