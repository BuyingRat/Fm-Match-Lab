// FM27 27.1.1+2511875, macOS x86_64 (LC_UUID D1D81C1A-44AD-3342-B6D4-B8DDF2EA6B61).
// Addresses and metadata only. Located by semantic literals, call graphs and argument flow.
// Private evidence: private/build-2511875/{resource,match,tactic}_mapping.json.
#pragma once
#define FM27_RVA(name, value) FM27_RVA_##name
#define FM27_MAC_UUID 0xD1,0xD8,0x1C,0x1A,0x44,0xAD,0x33,0x42,0xB6,0xD4,0xB8,0xDD,0xF2,0xEA,0x6B,0x61
#define FM27_MAC_ENGINE_VERSION 0x1b010001u   // match constructor writes it at +0xa2c
#define FM27_MAC_GAME_VERSION "27.1.1+2511875"
#define FM27_RVA_fn_preset_loader 0x2cfe0
#define FM27_RVA_fn_plan_ctor 0xd3fd0
#define FM27_RVA_fn_option_bit 0x5698c0
#define FM27_RVA_fn_file_open 0x4859360
#define FM27_RVA_fn_folder_open 0x485b460
#define FM27_RVA_fn_reader_factory 0x486d2f0
#define FM27_RVA_fn_pool_alloc 0x48a8560
#define FM27_RVA_fn_pool_free 0x48a89d0
#define FM27_RVA_fn_pool_get 0x48a8a80
#define FM27_RVA_fn_folder_query_ctor 0x48b6ef0
#define FM27_RVA_fn_resources_ctor 0x48b8740
#define FM27_RVA_fn_resource_types 0x48b95e0
#define FM27_RVA_fn_resource_json_type 0x48b9b30
#define FM27_RVA_fn_resources_finalise 0x48b9bb0
#define FM27_RVA_fn_register_root 0x48ba660
#define FM27_RVA_fn_resources_scan 0x48bad10
#define FM27_RVA_fn_folder_lookup 0x48bc7d0
#define FM27_RVA_fn_string_from_c 0x48dbe30
#define FM27_RVA_fn_symbol_make 0x48e0df0
#define FM27_RVA_fn_platform_init 0x48fafe0
#define FM27_RVA_fn_structured_post 0x490b160
#define FM27_RVA_fn_structured_ctor 0x492f1e0
#define FM27_RVA_fn_match_ctor 0x49e69c0
#define FM27_RVA_fn_match_dtor 0x49e76f0
#define FM27_RVA_fn_match_step 0x49ec340
#define FM27_RVA_fn_plan_dtor 0x4a4b540
#define FM27_RVA_fn_effective_oi 0x4e0cf90
#define FM27_RVA_fn_oi_row 0x4e0e190
#define FM27_RVA_fn_routine 0x4e21b80
#define FM27_RVA_fn_throw_preset 0x4e48270
#define FM27_RVA_fn_task_valid 0x4e4c200
#define FM27_RVA_fn_task_set 0x4e4c340
#define FM27_RVA_fn_priority_insert 0x4e6ebf0
#define FM27_RVA_fn_match_folder_open 0x4e7d4c0
#define FM27_RVA_fn_preset_load 0x4e7d620
#define FM27_RVA_fn_priority_list 0x4e82a40
#define FM27_RVA_fn_plan_set_formation 0x4e93780
#define FM27_RVA_fn_tac_write 0x4ea0e10
#define FM27_RVA_fn_tac_parse 0x4ea2130
#define FM27_RVA_fn_role_mask_ip 0x4ff14c0
#define FM27_RVA_fn_role_mask_oop 0x4ff15e0
#define FM27_RVA_fn_formation_valid 0x505a480
#define FM27_RVA_fn_policy_ip 0x5060ab0
#define FM27_RVA_fn_policy_oop 0x5063b60
#define FM27_RVA_fn_instruction_insert 0x5069de0
#define FM27_RVA_fn_style_symbols 0x506e500
#define FM27_RVA_fn_match_prepare 0x517bd20
#define FM27_RVA_fn_match_deserialize 0x517df40
#define FM27_RVA_fn_bootstrap 0x518d3d0
#define FM27_RVA_fn_interface_ctor 0x518e9a0
#define FM27_RVA_g_plan_defaults 0x5991058
#define FM27_RVA_g_deadball_types 0x5a7ac48
#define FM27_RVA_vt_benchmark_match 0x5c56718
#define FM27_RVA_g_resources 0x5d20a08
#define FM27_RVA_g_structured 0x5d20da0
#define FM27_RVA_g_file_manager 0x5d20f50
#define FM27_RVA_g_preset_loader 0x5d24420
#define FM27_RVA_g_xg_models 0x5d3df88
#define FM27_RVA_tlv_match_context 0x5d3e868
#define FM27_RVA_g_folder_key 0x5d4fef8
#define FM27_RVA_g_json_type_key 0x5d50308
#define FM27_RVA_g_default_types 0x5d503b0
#define FM27_RVA_g_xml_record_type 0x5d50460
#define FM27_RVA_g_updates_folder_sym 0x5d509d8
#define FM27_RVA_g_bootstrap_table 0x5d9be78
#define FM27_RVA_g_match_folder_sym 0x5d9bf00
#define FM27_RVA_g_interface 0x5d9c050
#define FM27_RVA_g_xg_query_key 0x5db7120
#define FM27_RVA_fn_exec_build 0   // reference only; never called
#define FM27_RVA_fn_exec_sample 0   // reference only; never called
#define FM27_RVA_seg_data_const_begin 0x5b2c000
#define FM27_RVA_seg_data_const_end 0x5d20000
#define FM27_RVA_image_text_end 0x5b2c000
