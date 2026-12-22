[简体中文](compat-TOOLS.zh-CN.md) · **English**　 · 　[PS16 guide](compat-README.en.md) · [Home](../../README.en.md) · [MCP & skills](../../docs/credits.en.md)

# PS 16.0 MCP tool reference

Codex App Server discovered 71 tools in the isolated editing instance. The read-only profile exposes 24. Use each tool’s MCP JSON Schema for types, ranges and constraints.

## P0 Studies and connections

| Tool | Access | Inputs | Behavior |
| --- | --- | --- | --- |
| `get_study_info` | Read only | None | Read study information and scene root. |
| `list_study_resources` | Read only | `offset`, `limit` | Page through physical resources, storage paths, inactive representations and SDK geometry counts. |
| `ps_connection_status` | Read only | None | Check the named pipe to the live instance and inspect the active study. |
| `study_close` | Isolated edit | None | Close a saved isolated study with the native command. |
| `study_create` | Isolated edit | `path` (required) | Create and save a blank PSZ in this run. Save existing edits first. |
| `study_open` | Isolated edit | `path` (required) | Open a PSZ from this run in standard mode. Save existing edits first. |
| `study_save` | Isolated edit | None | Save this run's study at its current path. |
| `study_save_as` | Isolated edit | `path` (required) | Save under an unused PSZ name in the same directory. |
| `study_status` | Read only | None | Report open state, path, platform and System Root. |

## P1 Scene

| Tool | Access | Inputs | Behavior |
| --- | --- | --- | --- |
| `copy_scene_object` | Isolated edit | `id` (required), `parent_id` (required) | Copy one object and the descendants included by SDK Paste. |
| `create_scene_object` | Isolated edit | `kind` (required), `name` (required), `parent_id`, `pose` | Create a frame, group, compound resource, resource, part or geometry component. Default pose is the world origin. |
| `create_solid_geometry` | Isolated edit | `component_id` (required), `kind` (required), `name` (required), `pose`, `dimensions_mm`, `radius_mm`, `height_mm` | Create a box, cylinder or sphere in a local component. Use world coordinates and millimetres. |
| `create_test_frame` | Isolated edit | `name` (required) | Create an undoable test frame in the isolated editable copy. |
| `delete_scene_object` | Isolated edit | `id` (required), `allow_children` | Remove the selected object. Explicitly allow children when present. |
| `find_scene_objects` | Read only | `root`, `ancestor_id`, `name_contains`, `sdk_type`, `offset`, `limit` | Filter by name substring and SDK type with pagination. |
| `get_object_attributes` | Read only | `id` (required) | Get SDK attributes and editability. |
| `get_object_geometry` | Read only | `id` (required) | Read the available world bounding box in mm, visibility, color and transparency. |
| `get_object_pose` | Read only | `id` (required), `relative_to_id` | Get global or relative pose in mm and degrees with SDK RPY_XYZ rotation. |
| `import_scene_component` | Isolated edit | `path` (required), `name` (required), `prototype_id`, `pose` | Insert a COJT or legacy CO directory from the run. An existing component of the same type can supply the prototype. |
| `inspect_object` | Read only | `id` (required) | Get name, type, parent and location properties by ID. |
| `list_children` | Read only | `root`, `parent_id`, `limit` | List direct children of a physical root, process root or object ID. |
| `move_scene_object` | Isolated edit | `id` (required), `parent_id` (required) | Change tree container while preserving world pose for locatable objects. |
| `rename_scene_object` | Isolated edit | `id` (required), `name` (required) | Rename a scene object where the SDK permits. |
| `save_scene_component` | Isolated edit | `component_id` (required), `path` (required) | End local modeling, save a new COJT within the run and verify the generated JT is nonempty. |
| `set_object_attachment` | Isolated edit | `id` (required), `attach_to_id` (required) | Attach or detach a physical object independently of tree parentage. |
| `set_object_display` | Isolated edit | `id` (required), `visible`, `rgb`, `transparency` | Change at least one of visibility, RGB or transparency. |
| `set_object_pose` | Isolated edit | `id` (required), `pose` (required) | Set translation and rotation in a reference frame. Default units are mm and degrees. |
| `set_scene_attribute` | Isolated edit | `id` (required), `key` (required), `value` (required) | Create, update or clear a TxTools.Mcp attribute with a string, number or null. |

## P2 Robots

| Tool | Access | Inputs | Behavior |
| --- | --- | --- | --- |
| `import_robot` | Isolated edit | `path` (required), `name` (required), `prototype_id`, `pose` | Import a robot from a COJT or legacy CO in this run, then check its SDK type. |
| `inspect_robot` | Read only | `robot_id` (required) | Inspect the model, joints, chain, limits, pose, base, flange, TCP and attached tools. |
| `list_robots` | Read only | `offset`, `limit` | Page through recognized robots and obtain robot_id for kinematics. |
| `robot_forward_kinematics` | Read only | `robot_id` (required), `joint_values`, `angle_unit`, `relative_to_id` | Compute the world TCP pose from supplied or current joints. Default units are degrees and mm. |
| `robot_inverse_kinematics` | Read only | `robot_id` (required), `pose`, `location_id` | Solve for a world pose or existing waypoint. Check reachability and solutions with forward kinematics. |
| `set_robot_base_pose` | Isolated edit | `robot_id` (required), `pose` (required) | Set the simulated robot base pose and read it back. |
| `set_robot_joints` | Isolated edit | `robot_id` (required), `joint_values` (required), `angle_unit` | Set simulated joints in inspect_robot order. Default units are degrees and mm. |
| `set_robot_system_frame` | Isolated edit | `robot_id` (required), `frame_id` (required), `action` (required) | Register or unregister an existing scene frame as a robot system frame. |
| `set_robot_target` | Isolated edit | `robot_id` (required), `pose`, `location_id` | Apply the nearest solution that passes forward kinematics and joint limits for a target TCP pose. |
| `set_robot_tcp_pose` | Isolated edit | `robot_id` (required), `pose` (required) | Adjust the existing TCP frame, optionally relative to the flange or a tool frame. |
| `set_robot_tool_mount` | Isolated edit | `robot_id` (required), `tool_id` (required), `action` (required), `tool_frame_id` | Mount or remove a simulated end effector defined as a tool. Align flange and tool base by default. |

## P3 Processes and paths

| Tool | Access | Inputs | Behavior |
| --- | --- | --- | --- |
| `process_change_link` | Isolated edit | `action` (required), `name`, `parent_id`, `from_id`, `to_id`, `link_id`, `offset_s` | Add a native execution dependency in a compound operation or remove it by ID. Delays use seconds. |
| `process_check_path` | Read only | `operation_id` (required), `max_segment_mm` | Check poses, Cartesian spacing and joint deltas in native order. Report discrete coverage. Check path collisions separately by simulation. |
| `process_create_operation` | Isolated edit | `name` (required), `kind` (required), `parent_id`, `robot_id`, `tool_id`, `duration_s` | Create a compound, generic robot, continuous robot, welding or timed non-simulation operation under a root or compound operation. |
| `process_create_waypoint` | Isolated edit | `operation_id` (required), `name` (required), `kind` (required), `pose` (required), `after_id`, `duration_s` | Insert a Via, optionally after a predecessor, or create a manufacturing weld point and projected location on a supported operation. |
| `process_delete_operation` | Isolated edit | `operation_id` (required), `cascade` | Remove an operation or location. Explicitly confirm cascading removal of children. |
| `process_inspect` | Read only | `operation_id` (required), `offset`, `limit` | Inspect direct children, robot assignment, precedence and controller parameters. |
| `process_move_after` | Isolated edit | `operation_id` (required), `after_id` (required) | Move a location after a sibling within an ordered parent. |
| `process_set_motion_parameter` | Isolated edit | `operation_id` (required), `parameter` (required), `value` (required) | Set an existing numeric, text or Boolean controller parameter and read it back. Inspect exact names and types first. |
| `process_set_waypoint_pose` | Isolated edit | `operation_id` (required), `pose` (required) | Update the world pose of a robot location or the projected location of a weld point. |
| `process_teach_waypoint` | Isolated edit | `operation_id` (required) | Teach the parent robot's current joint configuration while retaining the Cartesian target. |
| `process_update_operation` | Isolated edit | `operation_id` (required), `name`, `description`, `duration_s` | Change name, description or planned duration where supported. |

## P4 Simulation and collisions

| Tool | Access | Inputs | Behavior |
| --- | --- | --- | --- |
| `collision_check` | Read only | `mode`, `near_miss_mm`, `first_ids`, `second_ids`, `offset`, `limit` | Check the current geometry snapshot using defined pairs, the whole scene or two explicit sets. |
| `collision_configure_pair` | Isolated edit | `action` (required), `name`, `pair_id`, `first_ids`, `second_ids`, `near_miss_mm` | Create a native pair or enable, disable or remove a pair by ID. |
| `collision_list_pairs` | Read only | `offset`, `limit` | Page through pairs and their two object sets. |
| `simulation_control` | Isolated edit | `session_id` (required), `action` (required), `step_s` | Queue start, pause, resume, stop, rewind, step or release. Poll status for the result. |
| `simulation_export` | Isolated edit | `session_id` (required), `path` (required) | Export state, native messages and samples to a new JSON file under this run. |
| `simulation_prepare` | Isolated edit | `operation_id` (required), `sample_period_ms`, `max_samples`, `capture_collisions`, `mode`, `near_miss_mm` | Create an offline native player for an operation, optionally collecting collision snapshots. |
| `simulation_samples` | Read only | `session_id` (required), `offset`, `limit` | Page through timestamps, colliding objects and sampling errors. |
| `simulation_status` | Read only | None | Read the player, time, native completion events, targets reached and messages. |

## P5 Virtual I/O

| Tool | Access | Inputs | Behavior |
| --- | --- | --- | --- |
| `plc_add_module_rule` | Isolated edit | `module_id` (required), `source_signal_id` (required), `target_signal_id` (required), `operator` | Append a type-compatible copy or BOOL not assignment to a local CEE module. |
| `plc_create_device_logic` | Isolated edit | `object_id` (required) | Create native Logic Behavior on a supported isolated resource. |
| `plc_create_logic_pin` | Isolated edit | `object_id` (required), `name` (required), `pin_type` (required), `data_type`, `source_pin`, `operator` | Create a typed entry or derive a copy or inverted exit from an existing entry. |
| `plc_create_module` | Isolated edit | `name` (required) | Create a native CEE module in the isolated local PLC program. |
| `plc_create_signal` | Isolated edit | `name` (required), `signal_type` (required), `data_type` (required), `comment` | Create an unaddressed CEE signal. Input goes to the PLC and output comes from it. |
| `plc_delete_signal` | Isolated edit | `signal_id` (required) | Remove an unmapped standard signal with no attached logic pin. |
| `plc_inspect_device` | Read only | `object_id` (required) | Read PLC facets, behavior pins, actions, parameters and connected signals. |
| `plc_list_modules` | Read only | None | List native CEE modules and entries in the active program. |
| `plc_list_signals` | Read only | `name_filter`, `offset`, `limit` | Read signal metadata and external mapping state. |
| `plc_map_signal` | Isolated edit | `object_id` (required), `pin_type` (required), `pin_name` (required), `signal_id` (required), `connect` (required) | Connect or disconnect an unaddressed local signal and a logic pin. |
| `plc_read_signal` | Read only | `signal_id` (required) | Read the local runtime value of an unaddressed, unmapped signal. |
| `plc_virtual_device_cycle` | Isolated edit | `object_id` (required), `command_signal_id` (required), `feedback_signal_id` (required) | Run one MCP cycle. Read a BOOL command, update visibility and write observed visibility to BOOL feedback. |
| `plc_write_signal` | Isolated edit | `signal_id` (required), `value` (required) | Write an unmapped simulation signal and return SDK readback. |
