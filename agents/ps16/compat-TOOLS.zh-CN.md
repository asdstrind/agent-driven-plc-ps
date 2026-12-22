**简体中文** · [English](compat-TOOLS.en.md)　 · 　[PS16 适配](compat-README.md) · [首页](../../README.md) · [MCP 与 Skill](../../docs/credits.zh.md)

# PS 16.0 MCP 工具清单

实际 Codex App Server 从隔离编辑实例发现 71 项工具，其中 24 项在只读模式可见。参数类型、范围及附加约束由各工具的 MCP JSON Schema 提供。

## P0 工程与连接

| 工具 | 权限 | 输入字段 | 功能 |
| --- | --- | --- | --- |
| `get_study_info` | 只读 | 无 | 读取当前 PS 16.0 工程及场景树根节点。 |
| `list_study_resources` | 只读 | `offset`, `limit` | 分页检查物理场景的组件、存储路径、非建模表示及 SDK 几何对象数。 |
| `ps_connection_status` | 只读 | 无 | 检查与实际 PDPS 实例的命名管道连接及当前研究。 |
| `study_close` | 独立编辑 | 无 | 使用 PS 原生项目命令关闭已保存的独立验收工程。 |
| `study_create` | 独立编辑 | `path`（必填） | 在本次独立验收目录新建空白 PSZ 并首次保存。当前工程如有修改，须先调用 study_save。 |
| `study_open` | 独立编辑 | `path`（必填） | 以标准模式打开本次独立验收目录中的 PSZ。当前工程如有修改，须先调用 study_save。 |
| `study_save` | 独立编辑 | 无 | 保存本次独立验收工程到当前 PSZ。 |
| `study_save_as` | 独立编辑 | `path`（必填） | 将本次独立验收工程另存到同目录下未使用的 PSZ 名称。 |
| `study_status` | 只读 | 无 | 查询工程是否打开、文件路径、平台与 System Root。 |

## P1 场景

| 工具 | 权限 | 输入字段 | 功能 |
| --- | --- | --- | --- |
| `copy_scene_object` | 独立编辑 | `id`（必填）, `parent_id`（必填） | 通过 SDK Paste 复制单个场景对象及 SDK 随之复制的子对象。 |
| `create_scene_object` | 独立编辑 | `kind`（必填）, `name`（必填）, `parent_id`, `pose` | 创建坐标系、物理分组、复合资源、资源、零件或本地几何组件。pose 默认全局原点。 |
| `create_solid_geometry` | 独立编辑 | `component_id`（必填）, `kind`（必填）, `name`（必填）, `pose`, `dimensions_mm`, `radius_mm`, `height_mm` | 在本地组件中创建箱体、圆柱或球体。pose 按全局坐标定位，尺寸以毫米计。 |
| `create_test_frame` | 独立编辑 | `name`（必填） | 在已启用编辑的独立验收副本中创建可撤销的坐标系。 |
| `delete_scene_object` | 独立编辑 | `id`（必填）, `allow_children` | 删除指定对象。若有子对象，需明确设置 allow_children。 |
| `find_scene_objects` | 只读 | `root`, `ancestor_id`, `name_contains`, `sdk_type`, `offset`, `limit` | 按名称子串和 SDK 类型筛选场景对象，可分页。 |
| `get_object_attributes` | 只读 | `id`（必填） | 读取 SDK 对象属性和可修改状态。 |
| `get_object_geometry` | 只读 | `id`（必填） | 读取可用的几何包围盒、可见状态、颜色及透明度。包围盒使用全局毫米坐标。 |
| `get_object_pose` | 只读 | `id`（必填）, `relative_to_id` | 读取全局或相对指定坐标系的位姿。输出毫米和度，旋转采用 SDK RPY_XYZ。 |
| `import_scene_component` | 独立编辑 | `path`（必填）, `name`（必填）, `prototype_id`, `pose` | 插入测试运行目录内的 COJT 或旧版 CO 组件目录。可指定工程中现有同类型组件作为原型。 |
| `inspect_object` | 只读 | `id`（必填） | 按 ID 查询对象名称、类型、父级和位置属性。 |
| `list_children` | 只读 | `root`, `parent_id`, `limit` | 从物理根、工艺根或对象 ID 读取直接子对象。 |
| `move_scene_object` | 独立编辑 | `id`（必填）, `parent_id`（必填） | 改变对象所在的树容器。对可定位对象恢复全局位姿。 |
| `rename_scene_object` | 独立编辑 | `id`（必填）, `name`（必填） | 重命名 SDK 允许重命名的场景对象。 |
| `save_scene_component` | 独立编辑 | `component_id`（必填）, `path`（必填） | 结束已打开的本地组件建模并保存为独立验收目录内的新 COJT。校验 SDK 生成的非空 JT 文件。 |
| `set_object_attachment` | 独立编辑 | `id`（必填）, `attach_to_id`（必填） | 设置物理附着关系或解除附着。附着与场景树容器相互独立。 |
| `set_object_display` | 独立编辑 | `id`（必填）, `visible`, `rgb`, `transparency` | 设置显示、空白、RGB 颜色或透明度。至少提供一项。 |
| `set_object_pose` | 独立编辑 | `id`（必填）, `pose`（必填） | 按坐标系设置对象平移和旋转。pose 的角度默认用度，长度默认用毫米。 |
| `set_scene_attribute` | 独立编辑 | `id`（必填）, `key`（必填）, `value`（必填） | 创建、更新或移除 TxTools.Mcp 命名空间下的对象属性。value 为字符串、数值或 null。 |

## P2 机器人

| 工具 | 权限 | 输入字段 | 功能 |
| --- | --- | --- | --- |
| `import_robot` | 独立编辑 | `path`（必填）, `name`（必填）, `prototype_id`, `pose` | 从测试运行目录中的 COJT 或旧版 CO 组件插入机器人，并检查 SDK 类型。 |
| `inspect_robot` | 只读 | `robot_id`（必填） | 读取机器人模型、关节、运动学链、限位、当前位姿、基座、法兰、TCP 和已装配工具。 |
| `list_robots` | 只读 | `offset`, `limit` | 分页读取 SDK 识别的机器人。使用返回的 robot_id 调用运动学工具。 |
| `robot_forward_kinematics` | 只读 | `robot_id`（必填）, `joint_values`, `angle_unit`, `relative_to_id` | 通过 SDK 计算指定关节值的世界 TCP 位姿，无关节值时读取当前姿态的正解。旋转轴默认用度，滑动轴用毫米。 |
| `robot_inverse_kinematics` | 只读 | `robot_id`（必填）, `pose`, `location_id` | 求取世界目标位姿或已有机器人路径点的逆解。返回经 SDK 正解复核的可达性和关节解。 |
| `set_robot_base_pose` | 独立编辑 | `robot_id`（必填）, `pose`（必填） | 将仿真机器人的基坐标系放置到给定位姿，并从机器人读回基坐标系。 |
| `set_robot_joints` | 独立编辑 | `robot_id`（必填）, `joint_values`（必填）, `angle_unit` | 更新隔离工程中的仿真机器人关节。关节顺序见 inspect_robot，旋转轴默认用度，滑动轴用毫米。 |
| `set_robot_system_frame` | 独立编辑 | `robot_id`（必填）, `frame_id`（必填）, `action`（必填） | 将现有场景坐标系登记为机器人系统帧，或解除登记。 |
| `set_robot_target` | 独立编辑 | `robot_id`（必填）, `pose`, `location_id` | 将隔离工程中的仿真机器人摆到目标 TCP 位姿。应用最接近当前关节状态且通过正解和限位检查的解。 |
| `set_robot_tcp_pose` | 独立编辑 | `robot_id`（必填）, `pose`（必填） | 将机器人现有的 TCP 帧调整到给定位姿。可用法兰或工具帧作为相对坐标系。 |
| `set_robot_tool_mount` | 独立编辑 | `robot_id`（必填）, `tool_id`（必填）, `action`（必填）, `tool_frame_id` | 装配或拆卸已定义为工具的仿真末端执行器。默认对齐机器人法兰与工具基坐标系。 |

## P3 工艺与路径

| 工具 | 权限 | 输入字段 | 功能 |
| --- | --- | --- | --- |
| `process_change_link` | 独立编辑 | `action`（必填）, `name`, `parent_id`, `from_id`, `to_id`, `link_id`, `offset_s` | 创建复合工序内的原生执行依赖，或按链接 ID 删除。延迟单位为秒。 |
| `process_check_path` | 只读 | `operation_id`（必填）, `max_segment_mm` | 按原生顺序检查机器人路径的目标姿态、笛卡尔间距及相邻目标关节变化。返回离散检查范围，路径碰撞用仿真采样检查。 |
| `process_create_operation` | 独立编辑 | `name`（必填）, `kind`（必填）, `parent_id`, `robot_id`, `tool_id`, `duration_s` | 在工艺根或复合工序下创建复合、通用机器人、连续机器人、焊接或定时非仿真操作。 |
| `process_create_waypoint` | 独立编辑 | `operation_id`（必填）, `name`（必填）, `kind`（必填）, `pose`（必填）, `after_id`, `duration_s` | 在机器人路径上创建 Via，或在支持的工序下建立制造焊点及投影位置。可按指定前驱插入 Via。 |
| `process_delete_operation` | 独立编辑 | `operation_id`（必填）, `cascade` | 删除指定工序或位置。含有子工序时必须明确确认级联删除。 |
| `process_inspect` | 只读 | `operation_id`（必填）, `offset`, `limit` | 读取工序、直属子操作、机器人分配、先后约束及控制器参数。 |
| `process_move_after` | 独立编辑 | `operation_id`（必填）, `after_id`（必填） | 在支持有序子节点的工序中，把一个位置移到其同级前驱之后。 |
| `process_set_motion_parameter` | 独立编辑 | `operation_id`（必填）, `parameter`（必填）, `value`（必填） | 按控制器定义更新已有数值、字符串或布尔运动参数，返回 SDK 读回值。先用 process_inspect 查询精确参数名和类型。 |
| `process_set_waypoint_pose` | 独立编辑 | `operation_id`（必填）, `pose`（必填） | 更新指定机器人工序位置的世界位姿。焊点类型更新工程中的投影位置。 |
| `process_teach_waypoint` | 独立编辑 | `operation_id`（必填） | 把父工序机器人当前的关节构型示教到目标位置，保留既有笛卡尔目标。 |
| `process_update_operation` | 独立编辑 | `operation_id`（必填）, `name`, `description`, `duration_s` | 更新工序名称、描述或 SDK 允许修改的计划时长。 |

## P4 仿真与碰撞

| 工具 | 权限 | 输入字段 | 功能 |
| --- | --- | --- | --- |
| `collision_check` | 只读 | `mode`, `near_miss_mm`, `first_ids`, `second_ids`, `offset`, `limit` | 执行当前几何快照的原生碰撞检测。可按定义的检测对、全场景或显式两组对象检测。 |
| `collision_configure_pair` | 独立编辑 | `action`（必填）, `name`, `pair_id`, `first_ids`, `second_ids`, `near_miss_mm` | 创建碰撞检测对，或按 ID 启用、禁用、删除原生检测对。 |
| `collision_list_pairs` | 只读 | `offset`, `limit` | 分页读取工程中的碰撞检测对及其两个对象集合。 |
| `simulation_control` | 独立编辑 | `session_id`（必填）, `action`（必填）, `step_s` | 对离线播放器排队执行启动、暂停、继续、停止、回零、时间步进或释放。后续查询仿真状态确认执行结果。 |
| `simulation_export` | 独立编辑 | `session_id`（必填）, `path`（必填） | 把播放器状态、原生消息和已采集数据导出为独立测试目录内的新 JSON 文件。 |
| `simulation_prepare` | 独立编辑 | `operation_id`（必填）, `sample_period_ms`, `max_samples`, `capture_collisions`, `mode`, `near_miss_mm` | 为指定工序建立离线原生播放器。可选择对运行路径采集碰撞快照。 |
| `simulation_samples` | 只读 | `session_id`（必填）, `offset`, `limit` | 分页读取仿真采样时间、几何碰撞对象和采集错误。 |
| `simulation_status` | 只读 | 无 | 查询当前播放器、仿真时间、原生完成事件、到达目标数及仿真消息。 |

## P5 虚拟 I/O

| 工具 | 权限 | 输入字段 | 功能 |
| --- | --- | --- | --- |
| `plc_add_module_rule` | 独立编辑 | `module_id`（必填）, `source_signal_id`（必填）, `target_signal_id`（必填）, `operator` | 为本机 CEE 模块追加一项类型匹配的信号赋值，支持 copy 和 BOOL not。 |
| `plc_create_device_logic` | 独立编辑 | `object_id`（必填） | 在独立工程的可用资源上创建原生 Logic Behavior。 |
| `plc_create_logic_pin` | 独立编辑 | `object_id`（必填）, `name`（必填）, `pin_type`（必填）, `data_type`, `source_pin`, `operator` | 为原生 Logic Behavior 创建 typed entry 或根据现有 entry 创建 copy/not 计算的 exit。 |
| `plc_create_module` | 独立编辑 | `name`（必填） | 在独立工程的本机 PLC 程序中创建原生 CEE 模块。 |
| `plc_create_signal` | 独立编辑 | `name`（必填）, `signal_type`（必填）, `data_type`（必填）, `comment` | 在独立工程中创建无地址的 PS CEE 信号。input 表示送入 PLC，output 表示从 PLC 发出。 |
| `plc_delete_signal` | 独立编辑 | `signal_id`（必填） | 在独立工程中删除未映射且未接到逻辑引脚的普通信号。 |
| `plc_inspect_device` | 只读 | `object_id`（必填） | 查询对象的 PLC 层面、Logic Behavior 引脚、动作、参数和已连接的信号。 |
| `plc_list_modules` | 只读 | 无 | 列出当前 PLC 程序中的原生 CEE 模块和入口。 |
| `plc_list_signals` | 只读 | `name_filter`, `offset`, `limit` | 列出当前 PS 工程的 PLC 信号及外部映射状态。读取模型元数据。 |
| `plc_map_signal` | 独立编辑 | `object_id`（必填）, `pin_type`（必填）, `pin_name`（必填）, `signal_id`（必填）, `connect`（必填） | 连接或断开地址为空的本机 PLC 信号与 Logic Behavior 引脚。 |
| `plc_read_signal` | 只读 | `signal_id`（必填） | 读取当前 PLC 程序中地址为空且未映射的本机信号运行值。 |
| `plc_virtual_device_cycle` | 独立编辑 | `object_id`（必填）, `command_signal_id`（必填）, `feedback_signal_id`（必填） | 执行一次 MCP 本机虚拟扫描。读取 BOOL 指令，更新三维对象可见性，再把实际可见性写回 BOOL 反馈。 |
| `plc_write_signal` | 独立编辑 | `signal_id`（必填）, `value`（必填） | 在独立工程中写入未映射的仿真信号并返回 SDK 读回值。 |
