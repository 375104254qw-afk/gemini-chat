# ComfyUI Bridge Execution Feedback

- **Time**: 2026-12-27T11:41:57.786Z
- **Target**: `comfyui_scripts/stop_and_find_glasses_kf.py`
- **Source Commit**: `74e3735783e28b3208680169dab2838d52364d8e`
- **Status**: SUCCESS
- **Previews**: (none)

## Output
```text
=== 1. Stopping batch_worker_12shots.py & ComfyUI queue ===
Found worker PID: 20876
taskkill: SUCCESS: The process with PID 20876 has been terminated. 
Clear ComfyUI queue: 200
Interrupt ComfyUI current job: 200

=== 2. Searching for alternative keyframes / glasses ref images ===

--- D:\ComfyUI\assets ---
  [.] (13 images): ['char_head_turnaround_user.png', 'ref_boy.png', 'ref_boy_3view.png', 'ref_boy_3view_raw.png', 'ref_boy_short_sleeve_bak.png', 'ref_chips.png', 'ref_girl.png', 'ref_girl_3view.png', 'ref_girl_3view_raw.png', 'ref_girl_glasses_bak.png', 'ref_sofa.png', 'ref_sofa_9x16.png', 'ref_sofa_old_bak.png']
  [bg_plates] (3 images): ['bg_cam_A.png', 'bg_cam_B.png', 'bg_cam_C.png']
  [bg_plates_v5] (3 images): ['bg_cam_A.png', 'bg_cam_B.png', 'bg_cam_C.png']
  [candidates] (12 images): ['boys_5_compare.png', 'cand_boy_v1.png', 'cand_boy_v2.png', 'cand_boy_v3.png', 'cand_boy_v4.png', 'cand_boy_v5.png', 'cand_girl_v1.png', 'cand_girl_v2.png', 'cand_girl_v3.png', 'cand_girl_v4.png', 'cand_girl_v5.png', 'girls_5_compare.png']
  [keyframes_v2] (24 images): ['kf_01.png', 'kf_02.png', 'kf_03.png', 'kf_04.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_08.png', 'kf_09.png', 'kf_10.png', 'kf_11.png', 'kf_12.png', 'kf_13.png', 'kf_14.png', 'kf_15.png']
  [keyframes_v3] (13 images): ['kf_01.png', 'kf_02.png', 'kf_03.png', 'kf_04.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_08.png', 'kf_09.png', 'kf_10.png', 'kf_11.png', 'kf_12.png', 'kf_v3_sheet.png']
  [keyframes_v3\raw] (12 images): ['kf_raw_01.png', 'kf_raw_02.png', 'kf_raw_03.png', 'kf_raw_04.png', 'kf_raw_05.png', 'kf_raw_06.png', 'kf_raw_07.png', 'kf_raw_08.png', 'kf_raw_09.png', 'kf_raw_10.png', 'kf_raw_11.png', 'kf_raw_12.png']
  [keyframes_v4] (3 images): ['kf_01.png', 'kf_04.png', 'kf_07.png']
  [keyframes_v4\raw] (3 images): ['kf_raw_01.png', 'kf_raw_04.png', 'kf_raw_07.png']
  [keyframes_v5] (8 images): ['kf_01.png', 'kf_02.png', 'kf_03.png', 'kf_04.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_v5_sheet.png']
  [keyframes_v5\raw] (7 images): ['kf_raw_01.png', 'kf_raw_02.png', 'kf_raw_03.png', 'kf_raw_04.png', 'kf_raw_05.png', 'kf_raw_06.png', 'kf_raw_07.png']
  [voices\natural_v2] (2 images): ['boy_beats.png', 'girl_beats.png']

--- D:\ComfyUI\input ---
  [.] (76 images): ['act1_s2_kf_01_in.png', 'act1_s2_kf_02_in.png', 'act1_s2_kf_03_in.png', 'act1_s2_kf_04_in.png', 'act2_s2_kf_05_in.png', 'act2_s2_kf_06_in.png', 'act2_s2_kf_07_in.png', 'act2_s2_kf_08_in.png', 'act3_s2_kf_09_in.png', 'act3_s2_kf_10_in.png', 'act3_s2_kf_11_in.png', 'act3_s2_kf_12_in.png', 'bg_cam_A.png', 'bg_cam_B.png', 'bg_cam_C.png']

--- D:\ComfyUI\output ---
  [.] (200 images): ['act1_silent_01_00001.png', 'act1_silent_02_00001.png', 'act1_silent_03_00001.png', 'act1_silent_04_00001.png', 'act2_silent_05_00001.png', 'act2_silent_06_00001.png', 'act2_silent_07_00001.png', 'act2_silent_08_00001.png', 'act3_silent_09_00001.png', 'act3_silent_10_00001.png', 'act3_silent_11_00001.png', 'act3_silent_12_00001.png', 'hybrid_kf_01_00001_.png', 'hybrid_kf_01_00002_.png', 'hybrid_kf_02_00001_.png']
  [act1_kf_b] (15 images): ['act1_kf_01_04_b.png', 'act1_reroll_02_04.png', 'existing_04_check.png', 'kf_01.png', 'kf_02.png', 'kf_02b.png', 'kf_02b_raw.png', 'kf_03.png', 'kf_04.png', 'kf_rr_02a.png', 'kf_rr_02a_raw.png', 'kf_rr_04a.png', 'kf_rr_04a_raw.png', 'kf_rr_04b.png', 'kf_rr_04b_raw.png']
  [act1_silent_videos] (1 images): ['act1_videos_verify.png']
  [act2_kf_b] (8 images): ['act2_kf_05_08_b.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_08.png', 'kf_08_cmp.png', 'kf_08_fullswap.png', 'kf_08_raw.png']
  [act2_silent_videos] (1 images): ['act2_videos_verify.png']
  [act3_kf_b] (16 images): ['act3_11_12c_cmp.png', 'act3_kf_09_12_b.png', 'act3_kf_12_cmp.png', 'kf_09.png', 'kf_10.png', 'kf_11.png', 'kf_11_raw.png', 'kf_12.png', 'kf_12a_full.png', 'kf_12a_up.png', 'kf_12b_full.png', 'kf_12b_up.png', 'kf_12c_65.png', 'kf_12c_full.png', 'kf_12c_raw.png']
  [act3_silent_videos] (1 images): ['act3_videos_verify.png']
  [blender_assets\keyframes] (12 images): ['kf_01.png', 'kf_02.png', 'kf_03.png', 'kf_04.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_08.png', 'kf_09.png', 'kf_10.png', 'kf_11.png', 'kf_12.png']
  [blender_assets\refs] (10 images): ['char_head_turnaround_user.png', 'ref_boy_3view.png', 'ref_boy_A_long_sleeve.png', 'ref_boy_B_short_sleeve.png', 'ref_chips.png', 'ref_girl_3view.png', 'ref_girl_A_no_glasses.png', 'ref_girl_B_glasses.png', 'ref_sofa_9x16.png', 'ref_sofa_landscape.png']
  [blender_assets\sheets] (2 images): ['blender_kfs_sheet.png', 'blender_refs_sheet.png']
  [final_build] (3 images): ['final_1080p_all12_sheet.png', 'final_1080p_verify.png', 'review_576p_verify.png']
  [hybrid_keyframes] (12 images): ['kf_01.png', 'kf_02.png', 'kf_03.png', 'kf_04.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_08.png', 'kf_09.png', 'kf_10.png', 'kf_11.png', 'kf_12.png']
  [hybrid_wan22_segs] (8 images): ['seg_01B_start.png', 'seg_02B_start.png', 'seg_05B_start.png', 'seg_06B_start.png', 'seg_07B_start.png', 'seg_09B_start.png', 'seg_10B_start.png', 'seg_11B_start.png']
  [live_action_480p] (3 images): ['shot_01_raw_00001.png', 'shot_01_raw_v2_00001.png', 'shot_01_sync_00001.png']
  [patch_v3\keyframes] (6 images): ['kf_01.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_09.png', 'kf_10.png']
  [shots_v5_raw\tails] (17 images): ['tail_01A.png', 'tail_01B.png', 'tail_01C.png', 'tail_02A.png', 'tail_03A.png', 'tail_04A.png', 'tail_04B.png', 'tail_04C.png', 'tail_05A.png', 'tail_05B.png', 'tail_05C.png', 'tail_06A.png', 'tail_06B.png', 'tail_06C.png', 'tail_06D.png']
  [v7_keyframes] (12 images): ['kf_01.png', 'kf_02.png', 'kf_03.png', 'kf_04.png', 'kf_05.png', 'kf_06.png', 'kf_07.png', 'kf_08.png', 'kf_09.png', 'kf_10.png', 'kf_11.png', 'kf_12.png']
```
