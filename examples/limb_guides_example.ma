//Maya ASCII 2023 scene
//Name: limb_guides_example.ma
//Last modified: Mon, Oct 05, 2026 07:29:12 PM
//Codeset: 1252
requires maya "2023";
currentUnit -l centimeter -a degree -t film;
fileInfo "application" "maya";
fileInfo "product" "Maya 2023";
fileInfo "version" "2023";
fileInfo "cutIdentifier" "202211021031-847a9f9623";
fileInfo "osv" "Windows 11 Pro v2009 (Build: 26100)";
fileInfo "UUID" "C3A9E027-4233-738B-BC52-04A291E0BFE1";
createNode transform -s -n "persp";
	rename -uid "00F489C6-47FF-AB20-4709-819DD107EA4B";
	setAttr ".v" no;
	setAttr ".t" -type "double3" 28 21 28 ;
	setAttr ".r" -type "double3" -27.938352729602379 44.999999999999972 -5.172681101354183e-14 ;
createNode camera -s -n "perspShape" -p "persp";
	rename -uid "DC182E88-4CDA-D8E0-002E-AD823F53425C";
	setAttr -k off ".v" no;
	setAttr ".fl" 34.999999999999993;
	setAttr ".coi" 44.82186966202994;
	setAttr ".imn" -type "string" "persp";
	setAttr ".den" -type "string" "persp_depth";
	setAttr ".man" -type "string" "persp_mask";
	setAttr ".hc" -type "string" "viewSet -p %camera";
createNode transform -s -n "top";
	rename -uid "29F83F55-4C10-A037-252E-9BB9EA9C4C42";
	setAttr ".v" no;
	setAttr ".t" -type "double3" 0 1000.1 0 ;
	setAttr ".r" -type "double3" -90 0 0 ;
createNode camera -s -n "topShape" -p "top";
	rename -uid "1447414D-4BBC-66C1-24D9-6880CFE204EC";
	setAttr -k off ".v" no;
	setAttr ".rnd" no;
	setAttr ".coi" 1000.1;
	setAttr ".ow" 30;
	setAttr ".imn" -type "string" "top";
	setAttr ".den" -type "string" "top_depth";
	setAttr ".man" -type "string" "top_mask";
	setAttr ".hc" -type "string" "viewSet -t %camera";
	setAttr ".o" yes;
createNode transform -s -n "front";
	rename -uid "0059DF52-442F-C61C-F038-C492AE46142A";
	setAttr ".v" no;
	setAttr ".t" -type "double3" 0 0 1000.1 ;
createNode camera -s -n "frontShape" -p "front";
	rename -uid "79B0BDE7-4413-DCCF-FF13-779DCD59EC24";
	setAttr -k off ".v" no;
	setAttr ".rnd" no;
	setAttr ".coi" 1000.1;
	setAttr ".ow" 30;
	setAttr ".imn" -type "string" "front";
	setAttr ".den" -type "string" "front_depth";
	setAttr ".man" -type "string" "front_mask";
	setAttr ".hc" -type "string" "viewSet -f %camera";
	setAttr ".o" yes;
createNode transform -s -n "side";
	rename -uid "B9A7D6FA-43FB-0849-6ED2-A9872F1F1871";
	setAttr ".v" no;
	setAttr ".t" -type "double3" 1000.1 0 0 ;
	setAttr ".r" -type "double3" 0 90 0 ;
createNode camera -s -n "sideShape" -p "side";
	rename -uid "C7B3BF56-4BAD-5DC7-11D4-A7A05DE85DFD";
	setAttr -k off ".v" no;
	setAttr ".rnd" no;
	setAttr ".coi" 1000.1;
	setAttr ".ow" 30;
	setAttr ".imn" -type "string" "side";
	setAttr ".den" -type "string" "side_depth";
	setAttr ".man" -type "string" "side_mask";
	setAttr ".hc" -type "string" "viewSet -s %camera";
	setAttr ".o" yes;
createNode transform -n "rig_grp";
	rename -uid "E1647AC0-4142-0759-AF12-B58848274F23";
createNode transform -n "leg_r_module" -p "rig_grp";
	rename -uid "64AE022C-4C97-EF20-093C-A9A2B1635704";
	addAttr -ci true -sn "ik" -ln "ik" -nn "IK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "fk" -ln "fk" -nn "FK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "ikfk" -ln "ikfk" -nn "IKFK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "extra" -ln "extra" -nn "EXTRA" -dv 1 -min 0 -max 1 -at "bool";
	setAttr -cb on ".ik";
	setAttr -cb on ".fk";
	setAttr -cb on ".ikfk";
	setAttr -cb on ".extra";
createNode transform -n "leg_r_ik" -p "leg_r_module";
	rename -uid "4E411049-440D-CB9E-7C07-B8823F75D04F";
createNode transform -n "ankle_r_ik_srt_zero" -p "leg_r_ik";
	rename -uid "FA45D470-4046-54D7-F536-F4830B45BF2C";
	setAttr ".v" no;
createNode transform -n "ankle_r_ik_srt" -p "ankle_r_ik_srt_zero";
	rename -uid "4C66A960-4C78-4485-A629-8A88E0BBC19C";
createNode ikHandle -n "leg_r_ik_ikh" -p "ankle_r_ik_srt";
	rename -uid "6832AAED-421B-26BC-D91C-DEBC19F58D3B";
	setAttr ".t" -type "double3" -1.4210854715202004e-14 0 -1.7763568394002505e-15 ;
	setAttr ".r" -type "double3" 90.000000000001634 88.667780146130355 11.818382793002334 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000002 1.0000000000000004 ;
	setAttr ".roc" yes;
createNode poleVectorConstraint -n "leg_r_ik_ikh_pvcns" -p "leg_r_ik_ikh";
	rename -uid "0B495765-4721-05B9-F543-C3A03CA740F9";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "leg_r_pv_ik_ctrlW0" -dv 1 -min 0 
		-at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".rst" -type "double3" -32.34242405676374 -63.949291947996571 -4.6185277824406512e-14 ;
	setAttr -k on ".w0";
createNode transform -n "leg_r_pv_ik_ctrl_zero" -p "leg_r_ik";
	rename -uid "02CC726A-429D-0849-3AB7-CBA416FA8316";
createNode transform -n "leg_r_pv_ik_ctrl_spc" -p "leg_r_pv_ik_ctrl_zero";
	rename -uid "702F4230-46E5-D230-61B4-3BA30F6500A2";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['leg_r_pv_ik_ctrl_spc', ['body_ctrl', 'main_space', 'foot_r_ik_ctrl'], ['body', 'global', 'foot'], 'leg_r_pv_ik_ctrl', False, True, False], 'nodes': ['leg_r_pv_ik_ctrl_space_dmm', 'leg_r_pv_ik_ctrl_space_blm', 'leg_r_pv_ik_ctrl_body_space', 'leg_r_pv_ik_ctrl_global_space', 'leg_r_pv_ik_ctrl_foot_space']}";
createNode transform -n "leg_r_pv_ik_ctrl" -p "leg_r_pv_ik_ctrl_spc";
	rename -uid "DB14FB9E-4ACD-A0F3-1ED9-D895815785FB";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "body" -ln "body" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global" -ln "global" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "foot" -ln "foot" -min 0 -max 1 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".body";
	setAttr -k on ".global";
	setAttr -k on ".foot";
createNode nurbsCurve -n "leg_r_pv_ik_ctrlShape" -p "leg_r_pv_ik_ctrl";
	rename -uid "91619FB2-477D-DFD1-C1C3-378144CB5D3B";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".ls" 5;
	setAttr ".cc" -type "nurbsCurve" 
		1 13 0 no 3
		14 0 1 2 3 4 5 6 7 8 9 10 11 12 13
		14
		0 0 4
		4 0 0
		0 0 -4
		-4 0 0
		0 0 4
		0 4 0
		0 0 -4
		0 -4 0
		0 0 4
		0 4 0
		4 0 0
		0 -4 0
		-4 0 0
		0 4 0
		;
createNode transform -n "leg_r_pv_ik_ctrl_body_space" -p "leg_r_pv_ik_ctrl_zero";
	rename -uid "81A70FD9-4C1A-5DF4-5C8F-EBAAFD75E363";
createNode transform -n "leg_r_pv_ik_ctrl_global_space" -p "leg_r_pv_ik_ctrl_zero";
	rename -uid "AE61DDFA-40CC-D00C-05CF-81B44B6C5335";
createNode transform -n "leg_r_pv_ik_ctrl_foot_space" -p "leg_r_pv_ik_ctrl_zero";
	rename -uid "892F76F3-46D7-B65F-8925-60BB33D8B262";
createNode parentConstraint -n "leg_r_pv_ik_ctrl_zero_cns" -p "leg_r_pv_ik_ctrl_zero";
	rename -uid "47F5FED5-492A-A6AC-9B32-74B71356F94B";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".tg[0].tot" -type "double3" -11.040515909973921 50.257815871121231 55.969622301175356 ;
	setAttr ".tg[0].tor" -type "double3" 90 0 180 ;
	setAttr ".lr" -type "double3" 90 0 180 ;
	setAttr ".rst" -type "double3" -11.040515909973921 50.257815871121231 55.969622301175356 ;
	setAttr ".rsrr" -type "double3" 90 0 180 ;
	setAttr -k on ".w0";
createNode scaleConstraint -n "leg_r_pv_ik_ctrl_zero_scns" -p "leg_r_pv_ik_ctrl_zero";
	rename -uid "967A4FB6-4781-299C-69BC-F7AA2F218A9A";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".o" -type "double3" 1 -1 1 ;
	setAttr -k on ".w0";
createNode joint -n "leg_01_r_ik_jnt" -p "leg_r_ik";
	rename -uid "08A61A75-411E-989C-165C-8A9FD5395904";
	setAttr ".jo" -type "double3" -90.000000000000028 7.9413520334623504 88.667780146130369 ;
	setAttr ".ds" 2;
createNode joint -n "leg_02_r_ik_jnt" -p "leg_01_r_ik_jnt";
	rename -uid "0D5D2ECF-4E04-23B6-ADBA-E7B5440B8DC5";
	setAttr ".t" -type "double3" -43.428101501216922 -3.5527136788005009e-15 -5.3290705182007514e-15 ;
	setAttr ".r" -type "double3" -2.5856442887022498e-29 -1.1655194961996625e-28 6.3963129252871954e-13 ;
	setAttr ".jo" -type "double3" 0 0 -19.759734826463131 ;
	setAttr ".ds" 2;
createNode joint -n "leg_03_r_ik_jnt" -p "leg_02_r_ik_jnt";
	rename -uid "E5189503-4E09-D917-87D9-BD852FA4E2A2";
	setAttr ".t" -type "double3" -43.943145085439674 7.9936057773011271e-15 -1.7763568394002505e-15 ;
	setAttr ".ds" 2;
createNode ikEffector -n "leg_r_ik_eff" -p "leg_02_r_ik_jnt";
	rename -uid "FC465D58-41A4-6B09-F70C-099C74E80C23";
	setAttr ".v" no;
	setAttr ".hd" yes;
createNode transform -n "ankle_r_ik_footroll_srt_zero" -p "leg_r_ik";
	rename -uid "471D7037-453E-7EAA-7A66-D0926E896DED";
	setAttr ".v" no;
createNode transform -n "ankle_r_ik_footroll_srt" -p "ankle_r_ik_footroll_srt_zero";
	rename -uid "594FC790-41E3-E326-DB2F-ADAD8E8D762B";
createNode ikHandle -n "leg_r_ik_footroll_ikh" -p "ankle_r_ik_footroll_srt";
	rename -uid "DCC0702A-4D75-AEE4-6952-8E89BA948DDE";
	setAttr ".t" -type "double3" -1.4210854715202004e-14 0 -1.7763568394002505e-15 ;
	setAttr ".r" -type "double3" 90.000000000001634 88.667780146130355 11.818382793002334 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000002 1.0000000000000004 ;
	setAttr ".roc" yes;
createNode poleVectorConstraint -n "leg_r_ik_footroll_ikh_pvcns" -p "leg_r_ik_footroll_ikh";
	rename -uid "1AE18283-4392-1C2C-4013-2D98388B46FC";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "leg_r_pv_ik_ctrlW0" -dv 1 -min 0 
		-at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".rst" -type "double3" -32.34242405676374 -63.949291947996571 -4.6185277824406512e-14 ;
	setAttr -k on ".w0";
createNode joint -n "leg_01_r_ik_footroll_jnt" -p "leg_r_ik";
	rename -uid "02F0AB5F-4B77-4191-C86B-FBB5924D4DE0";
	setAttr ".jo" -type "double3" -90.000000000000028 7.9413520334623504 88.667780146130369 ;
	setAttr ".ds" 2;
createNode joint -n "leg_02_r_ik_footroll_jnt" -p "leg_01_r_ik_footroll_jnt";
	rename -uid "E3A539FD-4FB9-DF9D-0CC2-9F8EDB151261";
	setAttr ".t" -type "double3" -43.428101501216922 -3.5527136788005009e-15 -5.3290705182007514e-15 ;
	setAttr ".r" -type "double3" -2.5856442887022498e-29 -1.1655194961996625e-28 6.3963129252871954e-13 ;
	setAttr ".jo" -type "double3" 0 0 -19.759734826463131 ;
	setAttr ".ds" 2;
createNode joint -n "leg_03_r_ik_footroll_jnt" -p "leg_02_r_ik_footroll_jnt";
	rename -uid "1D4B8BDE-4D8C-03C9-3C6C-84ACE265E892";
	setAttr ".t" -type "double3" -43.943145085439674 7.9936057773011271e-15 -1.7763568394002505e-15 ;
	setAttr ".ds" 2;
createNode ikEffector -n "leg_r_ik_footroll_eff" -p "leg_02_r_ik_footroll_jnt";
	rename -uid "546983C7-445B-CA71-D3B1-0591C5214313";
	setAttr ".v" no;
	setAttr ".hd" yes;
createNode transform -n "leg_r_fk" -p "leg_r_module";
	rename -uid "D663E6E3-4C4C-21E1-B2C3-ACBA9AF5A1FB";
createNode transform -n "upperleg_r_fk_ctrl_zero" -p "leg_r_fk";
	rename -uid "3BC00AA6-4743-997C-37C8-CFBEA02BDEC9";
createNode transform -n "upperleg_r_fk_ctrl_spc" -p "upperleg_r_fk_ctrl_zero";
	rename -uid "A362E017-4B8B-EE54-0436-AAA9D2D4B3F7";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['upperleg_r_fk_ctrl_spc', ['body_ctrl', 'main_space'], ['body', 'global'], 'upperleg_r_fk_ctrl', True, True, False], 'nodes': ['upperleg_r_fk_ctrl_space_translate_dmm', 'upperleg_r_fk_ctrl_space_rotate_dmm', 'upperleg_r_fk_ctrl_space_translate_blm', 'upperleg_r_fk_ctrl_space_rotate_blm', 'upperleg_r_fk_ctrl_body_space', 'upperleg_r_fk_ctrl_global_space']}";
createNode transform -n "upperleg_r_fk_ctrl" -p "upperleg_r_fk_ctrl_spc";
	rename -uid "5EE5564C-4A11-DB21-5A50-DAA6E3228F3E";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "body_translate" -ln "body_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body_rotate" -ln "body_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_translate" -ln "global_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_rotate" -ln "global_rotate" -min 0 -max 1 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".body_translate";
	setAttr -k on ".body_rotate";
	setAttr -k on ".global_translate";
	setAttr -k on ".global_rotate";
createNode nurbsCurve -n "upperleg_r_fk_ctrlShape" -p "upperleg_r_fk_ctrl";
	rename -uid "2C806B56-4F34-52EB-0280-4CA887ADE13B";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		7.3478807948841188e-16 -12 7.3478807948841188e-16
		6.7885566737262021e-16 -11.08655439013544 -4.5922011883810772
		5.1957363374129592e-16 -8.4852813742385695 -8.4852813742385713
		2.8119122431957785e-16 -4.5922011883810772 -11.08655439013544
		-3.6585070926957735e-32 5.9747955006177597e-16 -12
		-2.8119122431957795e-16 4.592201188381078 -11.08655439013544
		-5.1957363374129612e-16 8.4852813742385713 -8.4852813742385695
		-6.788556673726203e-16 11.086554390135442 -4.5922011883810763
		-7.3478807948841188e-16 12 1.2636133648368699e-15
		-6.7885566737262021e-16 11.08655439013544 4.5922011883810789
		-5.1957363374129582e-16 8.4852813742385678 8.4852813742385713
		-2.8119122431957771e-16 4.5922011883810745 11.086554390135442
		1.5895186753717791e-31 -2.5958809943870575e-15 12
		2.8119122431957805e-16 -4.5922011883810798 11.08655439013544
		5.1957363374129612e-16 -8.4852813742385713 8.4852813742385678
		6.7885566737262021e-16 -11.08655439013544 4.5922011883810736
		7.3478807948841178e-16 -11.999999999999996 -3.928148623937245e-15
		;
createNode transform -n "lowerleg_r_fk_ctrl_zero" -p "upperleg_r_fk_ctrl";
	rename -uid "D4D28E1F-482B-BAF7-C8FA-18B08E0AA9ED";
	setAttr ".t" -type "double3" -43.428101501216922 -5.3290705182007514e-15 -5.3290705182007514e-15 ;
	setAttr ".r" -type "double3" 0 0 -19.759734826463141 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000002 1.0000000000000002 ;
createNode transform -n "lowerleg_r_fk_ctrl" -p "lowerleg_r_fk_ctrl_zero";
	rename -uid "590C1F3B-4C31-4E5A-02FB-4BA29854232D";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
createNode nurbsCurve -n "lowerleg_r_fk_ctrlShape" -p "lowerleg_r_fk_ctrl";
	rename -uid "41F76D05-4FAF-26EF-DF2C-AA9EE078C445";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		4.8985871965894128e-16 -8 4.8985871965894128e-16
		4.525704449150801e-16 -7.3910362600902939 -3.0614674589207178
		3.4638242249419727e-16 -5.6568542494923797 -5.6568542494923806
		1.8746081621305189e-16 -3.0614674589207178 -7.3910362600902939
		-2.439004728463849e-32 3.9831970004118395e-16 -8
		-1.8746081621305197e-16 3.0614674589207187 -7.3910362600902939
		-3.4638242249419741e-16 5.6568542494923815 -5.6568542494923797
		-4.525704449150802e-16 7.3910362600902948 -3.0614674589207174
		-4.8985871965894128e-16 8 8.4240890989124657e-16
		-4.525704449150801e-16 7.391036260090293 3.0614674589207191
		-3.4638242249419722e-16 5.6568542494923788 5.6568542494923815
		-1.8746081621305182e-16 3.0614674589207165 7.3910362600902948
		1.0596791169145194e-31 -1.7305873295913717e-15 8
		1.8746081621305204e-16 -3.06146745892072 7.391036260090293
		3.4638242249419741e-16 -5.6568542494923815 5.6568542494923779
		4.525704449150801e-16 -7.3910362600902939 3.0614674589207156
		4.8985871965894118e-16 -7.9999999999999982 -2.6187657492914969e-15
		;
createNode transform -n "ankle_r_fk_srt_zero" -p "lowerleg_r_fk_ctrl";
	rename -uid "6BA699C6-45EB-0D23-F0AE-F48E6DBB0218";
	setAttr ".t" -type "double3" -43.94314508543966 5.3290705182007514e-15 3.5527136788005009e-15 ;
	setAttr ".s" -type "double3" 0.99999999999999989 1.0000000000000002 0.99999999999999989 ;
createNode transform -n "ankle_r_fk_srt" -p "ankle_r_fk_srt_zero";
	rename -uid "859694D2-4B2A-F4D3-90B8-E4AEA614F5B8";
createNode transform -n "upperleg_r_fk_ctrl_body_space" -p "upperleg_r_fk_ctrl_zero";
	rename -uid "AB104F66-45D0-510E-E666-3EBC8183C0A0";
	setAttr ".s" -type "double3" 1 0.99999999999999989 1.0000000000000002 ;
createNode transform -n "upperleg_r_fk_ctrl_global_space" -p "upperleg_r_fk_ctrl_zero";
	rename -uid "395DDF7A-4D48-0834-2A9E-27BECF3EA2A6";
	setAttr ".s" -type "double3" 1 0.99999999999999989 1.0000000000000002 ;
createNode transform -n "leg_r_ikfk" -p "leg_r_module";
	rename -uid "445785B1-4ECB-B372-B358-378F0C7B8A51";
createNode transform -n "leg_01_r_fk_srt" -p "leg_r_ikfk";
	rename -uid "752663AD-4B1D-03F4-BA15-0DBCCEB01A8D";
createNode transform -n "leg_02_r_fk_srt" -p "leg_01_r_fk_srt";
	rename -uid "D992078E-467D-371E-31A5-FD9CCAA9D7EF";
createNode transform -n "leg_03_r_fk_srt" -p "leg_02_r_fk_srt";
	rename -uid "A9ED411E-4FE3-6635-B503-B288274EC30A";
createNode transform -n "leg_01_r_ik_srt" -p "leg_r_ikfk";
	rename -uid "86DBAF33-4AA7-5C96-53C4-F9A45BD59E1D";
createNode transform -n "leg_02_r_ik_srt" -p "leg_01_r_ik_srt";
	rename -uid "1F59451C-49D1-88CE-3F31-EC9387016D6A";
createNode transform -n "leg_03_r_ik_srt" -p "leg_02_r_ik_srt";
	rename -uid "814105C0-4434-8B58-FA91-DDA60E9C189B";
createNode transform -n "leg_01_r_ikfk_srt" -p "leg_r_ikfk";
	rename -uid "DA1CA089-4F80-98D6-0B5F-4486AA2C576E";
createNode transform -n "leg_02_r_ikfk_srt" -p "leg_01_r_ikfk_srt";
	rename -uid "88E6C63F-48AC-21FB-25D3-5E826F51B10D";
createNode transform -n "leg_03_r_ikfk_srt" -p "leg_02_r_ikfk_srt";
	rename -uid "64E8ABB8-436A-0DAB-37AC-CD8DD1D82366";
createNode transform -n "leg_r_extra" -p "leg_r_module";
	rename -uid "5CF0C55F-4AE6-2D16-DFEC-08B4F9D52B98";
createNode transform -n "leg_l_module" -p "rig_grp";
	rename -uid "B0BB5F25-4CD9-A3BB-0858-A9A3D3A4B12F";
	addAttr -ci true -sn "ik" -ln "ik" -nn "IK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "fk" -ln "fk" -nn "FK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "ikfk" -ln "ikfk" -nn "IKFK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "extra" -ln "extra" -nn "EXTRA" -dv 1 -min 0 -max 1 -at "bool";
	setAttr -cb on ".ik";
	setAttr -cb on ".fk";
	setAttr -cb on ".ikfk";
	setAttr -cb on ".extra";
createNode transform -n "leg_l_ik" -p "leg_l_module";
	rename -uid "F90A68A6-4067-2B16-86D5-FF81A64031DF";
createNode transform -n "ankle_l_ik_srt_zero" -p "leg_l_ik";
	rename -uid "2C76487F-4024-2938-A428-85BE4ED0FB7B";
	setAttr ".v" no;
createNode transform -n "ankle_l_ik_srt" -p "ankle_l_ik_srt_zero";
	rename -uid "7C743AD8-46DE-77ED-F7C7-A48AE62C0E5D";
createNode ikHandle -n "leg_l_ik_ikh" -p "ankle_l_ik_srt";
	rename -uid "575A1FDD-4762-98B8-C823-F1B62D56CAE1";
	setAttr ".t" -type "double3" 7.1054273576010019e-15 2.6645352591003757e-15 -7.1054273576010019e-15 ;
	setAttr ".r" -type "double3" -89.999999999999446 88.667780146130355 11.818382793001287 ;
	setAttr ".s" -type "double3" 1 1.0000000000000002 1.0000000000000004 ;
	setAttr ".roc" yes;
createNode poleVectorConstraint -n "leg_l_ik_ikh_pvcns" -p "leg_l_ik_ikh";
	rename -uid "9CF4653E-469E-43C7-6BCF-0F8C58D92816";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "leg_l_pv_ik_ctrlW0" -dv 1 -min 0 
		-at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".rst" -type "double3" 32.342424056763754 63.949291947996571 3.730349362740526e-14 ;
	setAttr -k on ".w0";
createNode transform -n "leg_l_pv_ik_ctrl_zero" -p "leg_l_ik";
	rename -uid "450FE796-4221-6654-CBAD-D5A2ECCE25D4";
createNode transform -n "leg_l_pv_ik_ctrl_spc" -p "leg_l_pv_ik_ctrl_zero";
	rename -uid "B0594FB0-445A-D598-57E9-9EB741DB7401";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['leg_l_pv_ik_ctrl_spc', ['body_ctrl', 'main_space', 'foot_l_ik_ctrl'], ['body', 'global', 'foot'], 'leg_l_pv_ik_ctrl', False, True, False], 'nodes': ['leg_l_pv_ik_ctrl_space_dmm', 'leg_l_pv_ik_ctrl_space_blm', 'leg_l_pv_ik_ctrl_body_space', 'leg_l_pv_ik_ctrl_global_space', 'leg_l_pv_ik_ctrl_foot_space']}";
createNode transform -n "leg_l_pv_ik_ctrl" -p "leg_l_pv_ik_ctrl_spc";
	rename -uid "8367EEEA-4C7D-DF00-AB9E-D29572B363F3";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "body" -ln "body" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global" -ln "global" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "foot" -ln "foot" -min 0 -max 1 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".body";
	setAttr -k on ".global";
	setAttr -k on ".foot";
createNode nurbsCurve -n "leg_l_pv_ik_ctrlShape" -p "leg_l_pv_ik_ctrl";
	rename -uid "9DF46F79-46EF-415B-319A-B3B4E0A0A178";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".ls" 5;
	setAttr ".cc" -type "nurbsCurve" 
		1 13 0 no 3
		14 0 1 2 3 4 5 6 7 8 9 10 11 12 13
		14
		0 0 4
		4 0 0
		0 0 -4
		-4 0 0
		0 0 4
		0 4 0
		0 0 -4
		0 -4 0
		0 0 4
		0 4 0
		4 0 0
		0 -4 0
		-4 0 0
		0 4 0
		;
createNode transform -n "leg_l_pv_ik_ctrl_body_space" -p "leg_l_pv_ik_ctrl_zero";
	rename -uid "7374116B-4658-38DE-1DDC-62978DA74EE6";
createNode transform -n "leg_l_pv_ik_ctrl_global_space" -p "leg_l_pv_ik_ctrl_zero";
	rename -uid "65A64D44-4271-AA12-C27A-6F887BF25F0D";
createNode transform -n "leg_l_pv_ik_ctrl_foot_space" -p "leg_l_pv_ik_ctrl_zero";
	rename -uid "A9AEC191-498C-1BAF-5441-97A9EDD63CC3";
createNode parentConstraint -n "leg_l_pv_ik_ctrl_zero_cns" -p "leg_l_pv_ik_ctrl_zero";
	rename -uid "09CD1A6F-4A53-5058-77E7-518F79443304";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".tg[0].tot" -type "double3" 11.040515909973921 50.257815871121231 55.969622301175356 ;
	setAttr ".tg[0].tor" -type "double3" -90 0 0 ;
	setAttr ".lr" -type "double3" -90 0 0 ;
	setAttr ".rst" -type "double3" 11.040515909973921 50.257815871121231 55.969622301175356 ;
	setAttr ".rsrr" -type "double3" -90 0 0 ;
	setAttr -k on ".w0";
createNode scaleConstraint -n "leg_l_pv_ik_ctrl_zero_scns" -p "leg_l_pv_ik_ctrl_zero";
	rename -uid "5D192829-407F-1534-31FE-A0BE3F4207E6";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr -k on ".w0";
createNode joint -n "leg_01_l_ik_jnt" -p "leg_l_ik";
	rename -uid "8A6B2A31-42D4-1D28-9A32-E6ABD12E6E92";
	setAttr ".jo" -type "double3" 89.999999999999972 -7.9413520334623424 -88.667780146130355 ;
	setAttr ".ds" 2;
createNode joint -n "leg_02_l_ik_jnt" -p "leg_01_l_ik_jnt";
	rename -uid "20060FFC-49A4-2955-CFF3-00A32E8EE613";
	setAttr ".t" -type "double3" 43.428101501216922 1.2434497875801753e-14 3.5527136788005009e-15 ;
	setAttr ".jo" -type "double3" 0 0 -19.759734826463131 ;
	setAttr ".ds" 2;
createNode joint -n "leg_03_l_ik_jnt" -p "leg_02_l_ik_jnt";
	rename -uid "013CBEB7-4060-FAA2-A40D-678C70F66B05";
	setAttr ".t" -type "double3" 43.943145085439667 -8.8817841970012523e-16 7.1054273576010019e-15 ;
	setAttr ".ds" 2;
createNode ikEffector -n "leg_l_ik_eff" -p "leg_02_l_ik_jnt";
	rename -uid "BB89EBDD-4B16-8D5F-C4A8-55B293975A7F";
	setAttr ".v" no;
	setAttr ".hd" yes;
createNode transform -n "ankle_l_ik_footroll_srt_zero" -p "leg_l_ik";
	rename -uid "85FBC65E-44C9-62E2-2501-6EB93E34C2EE";
	setAttr ".v" no;
createNode transform -n "ankle_l_ik_footroll_srt" -p "ankle_l_ik_footroll_srt_zero";
	rename -uid "D466017B-4D56-A4A9-64BD-BA9789314246";
createNode ikHandle -n "leg_l_ik_footroll_ikh" -p "ankle_l_ik_footroll_srt";
	rename -uid "4CB55F41-45F7-09D2-91E0-F296902CCA5C";
	setAttr ".t" -type "double3" 7.1054273576010019e-15 2.6645352591003757e-15 -7.1054273576010019e-15 ;
	setAttr ".r" -type "double3" -89.999999999999446 88.667780146130355 11.818382793001287 ;
	setAttr ".s" -type "double3" 1 1.0000000000000002 1.0000000000000004 ;
	setAttr ".roc" yes;
createNode poleVectorConstraint -n "leg_l_ik_footroll_ikh_pvcns" -p "leg_l_ik_footroll_ikh";
	rename -uid "B3B7428F-4B74-CB9F-3AE4-62B0CCBA01A9";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "leg_l_pv_ik_ctrlW0" -dv 1 -min 0 
		-at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".rst" -type "double3" 32.342424056763754 63.949291947996571 3.730349362740526e-14 ;
	setAttr -k on ".w0";
createNode joint -n "leg_01_l_ik_footroll_jnt" -p "leg_l_ik";
	rename -uid "1BE14750-4943-3C86-A677-6582D700C7E4";
	setAttr ".jo" -type "double3" 89.999999999999972 -7.9413520334623424 -88.667780146130355 ;
	setAttr ".ds" 2;
createNode joint -n "leg_02_l_ik_footroll_jnt" -p "leg_01_l_ik_footroll_jnt";
	rename -uid "8A001A36-49BA-421F-7339-A699DEDCED63";
	setAttr ".t" -type "double3" 43.428101501216922 1.2434497875801753e-14 3.5527136788005009e-15 ;
	setAttr ".jo" -type "double3" 0 0 -19.759734826463131 ;
	setAttr ".ds" 2;
createNode joint -n "leg_03_l_ik_footroll_jnt" -p "leg_02_l_ik_footroll_jnt";
	rename -uid "02058FDE-4EDB-7BED-ECAF-E69DBEF54989";
	setAttr ".t" -type "double3" 43.943145085439667 -8.8817841970012523e-16 7.1054273576010019e-15 ;
	setAttr ".ds" 2;
createNode ikEffector -n "leg_l_ik_footroll_eff" -p "leg_02_l_ik_footroll_jnt";
	rename -uid "57484660-46C7-BCBA-84F3-9E932FA9CEED";
	setAttr ".v" no;
	setAttr ".hd" yes;
createNode transform -n "leg_l_fk" -p "leg_l_module";
	rename -uid "8B1169F8-4004-360E-5213-5F91F3A82921";
createNode transform -n "upperleg_l_fk_ctrl_zero" -p "leg_l_fk";
	rename -uid "5CB5748D-4C9C-FF8F-5DEC-C29C64E9218E";
createNode transform -n "upperleg_l_fk_ctrl_spc" -p "upperleg_l_fk_ctrl_zero";
	rename -uid "C3A8F8E2-49EE-D546-9B50-BCBEABDA7BDC";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['upperleg_l_fk_ctrl_spc', ['body_ctrl', 'main_space'], ['body', 'global'], 'upperleg_l_fk_ctrl', True, True, False], 'nodes': ['upperleg_l_fk_ctrl_space_translate_dmm', 'upperleg_l_fk_ctrl_space_rotate_dmm', 'upperleg_l_fk_ctrl_space_translate_blm', 'upperleg_l_fk_ctrl_space_rotate_blm', 'upperleg_l_fk_ctrl_body_space', 'upperleg_l_fk_ctrl_global_space']}";
createNode transform -n "upperleg_l_fk_ctrl" -p "upperleg_l_fk_ctrl_spc";
	rename -uid "B876E2A3-4391-AB5F-280A-99908A42A3D2";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "body_translate" -ln "body_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body_rotate" -ln "body_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_translate" -ln "global_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_rotate" -ln "global_rotate" -min 0 -max 1 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".body_translate";
	setAttr -k on ".body_rotate";
	setAttr -k on ".global_translate";
	setAttr -k on ".global_rotate";
createNode nurbsCurve -n "upperleg_l_fk_ctrlShape" -p "upperleg_l_fk_ctrl";
	rename -uid "98626574-47DB-683E-4BDE-04B5A5397AC2";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		7.3478807948841188e-16 -12 7.3478807948841188e-16
		6.7885566737262021e-16 -11.08655439013544 -4.5922011883810772
		5.1957363374129592e-16 -8.4852813742385695 -8.4852813742385713
		2.8119122431957785e-16 -4.5922011883810772 -11.08655439013544
		-3.6585070926957735e-32 5.9747955006177597e-16 -12
		-2.8119122431957795e-16 4.592201188381078 -11.08655439013544
		-5.1957363374129612e-16 8.4852813742385713 -8.4852813742385695
		-6.788556673726203e-16 11.086554390135442 -4.5922011883810763
		-7.3478807948841188e-16 12 1.2636133648368699e-15
		-6.7885566737262021e-16 11.08655439013544 4.5922011883810789
		-5.1957363374129582e-16 8.4852813742385678 8.4852813742385713
		-2.8119122431957771e-16 4.5922011883810745 11.086554390135442
		1.5895186753717791e-31 -2.5958809943870575e-15 12
		2.8119122431957805e-16 -4.5922011883810798 11.08655439013544
		5.1957363374129612e-16 -8.4852813742385713 8.4852813742385678
		6.7885566737262021e-16 -11.08655439013544 4.5922011883810736
		7.3478807948841178e-16 -11.999999999999996 -3.928148623937245e-15
		;
createNode transform -n "lowerleg_l_fk_ctrl_zero" -p "upperleg_l_fk_ctrl";
	rename -uid "32FECDB4-42E7-D67B-5F34-6EB4A05DA273";
	setAttr ".t" -type "double3" 43.428101501216936 1.4210854715202004e-14 3.5527136788005009e-15 ;
	setAttr ".r" -type "double3" 0 0 -19.759734826463131 ;
	setAttr ".s" -type "double3" 1 1 0.99999999999999989 ;
createNode transform -n "lowerleg_l_fk_ctrl" -p "lowerleg_l_fk_ctrl_zero";
	rename -uid "CAFF233F-4611-9730-A31B-B29A2FCBD8E9";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
createNode nurbsCurve -n "lowerleg_l_fk_ctrlShape" -p "lowerleg_l_fk_ctrl";
	rename -uid "C3826405-47B9-E511-DABD-CF8489D39119";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		4.8985871965894128e-16 -8 4.8985871965894128e-16
		4.525704449150801e-16 -7.3910362600902939 -3.0614674589207178
		3.4638242249419727e-16 -5.6568542494923797 -5.6568542494923806
		1.8746081621305189e-16 -3.0614674589207178 -7.3910362600902939
		-2.439004728463849e-32 3.9831970004118395e-16 -8
		-1.8746081621305197e-16 3.0614674589207187 -7.3910362600902939
		-3.4638242249419741e-16 5.6568542494923815 -5.6568542494923797
		-4.525704449150802e-16 7.3910362600902948 -3.0614674589207174
		-4.8985871965894128e-16 8 8.4240890989124657e-16
		-4.525704449150801e-16 7.391036260090293 3.0614674589207191
		-3.4638242249419722e-16 5.6568542494923788 5.6568542494923815
		-1.8746081621305182e-16 3.0614674589207165 7.3910362600902948
		1.0596791169145194e-31 -1.7305873295913717e-15 8
		1.8746081621305204e-16 -3.06146745892072 7.391036260090293
		3.4638242249419741e-16 -5.6568542494923815 5.6568542494923779
		4.525704449150801e-16 -7.3910362600902939 3.0614674589207156
		4.8985871965894118e-16 -7.9999999999999982 -2.6187657492914969e-15
		;
createNode transform -n "ankle_l_fk_srt_zero" -p "lowerleg_l_fk_ctrl";
	rename -uid "F9EF00B7-4781-58EB-9736-D2963C53A27F";
	setAttr ".t" -type "double3" 43.94314508543966 -7.1054273576010019e-15 5.3290705182007514e-15 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000002 1 ;
createNode transform -n "ankle_l_fk_srt" -p "ankle_l_fk_srt_zero";
	rename -uid "912DC9E0-410B-D0CF-CF4C-DBA83C26196E";
createNode transform -n "upperleg_l_fk_ctrl_body_space" -p "upperleg_l_fk_ctrl_zero";
	rename -uid "CB1EFF37-4017-CFC8-6ACC-E688300374DA";
	setAttr ".s" -type "double3" 1 0.99999999999999989 1.0000000000000002 ;
createNode transform -n "upperleg_l_fk_ctrl_global_space" -p "upperleg_l_fk_ctrl_zero";
	rename -uid "BACC76CE-44C3-E8B5-44EE-45971980DBAA";
	setAttr ".s" -type "double3" 1 0.99999999999999989 1.0000000000000002 ;
createNode transform -n "leg_l_ikfk" -p "leg_l_module";
	rename -uid "6E5C57EB-4F34-C10F-9DD1-0B9FB9C502A6";
createNode transform -n "leg_01_l_fk_srt" -p "leg_l_ikfk";
	rename -uid "B9D3EB08-4FB9-3EC0-0381-D49624541E58";
createNode transform -n "leg_02_l_fk_srt" -p "leg_01_l_fk_srt";
	rename -uid "0AC54483-4F58-2C1E-6AD3-D6AA89F32F58";
createNode transform -n "leg_03_l_fk_srt" -p "leg_02_l_fk_srt";
	rename -uid "6011FD42-4C20-A777-03F4-B385E5FBC7C8";
createNode transform -n "leg_01_l_ik_srt" -p "leg_l_ikfk";
	rename -uid "C84261B6-4BAB-7424-1B2F-DD8E22C90B2C";
createNode transform -n "leg_02_l_ik_srt" -p "leg_01_l_ik_srt";
	rename -uid "78CD2084-42B7-C39C-DE9A-A6883D26A0A1";
createNode transform -n "leg_03_l_ik_srt" -p "leg_02_l_ik_srt";
	rename -uid "8C920A02-4E6B-9ED4-DB79-95834CF06690";
createNode transform -n "leg_01_l_ikfk_srt" -p "leg_l_ikfk";
	rename -uid "CE0D916B-41A7-CEB5-C078-B38EA63B9C43";
createNode transform -n "leg_02_l_ikfk_srt" -p "leg_01_l_ikfk_srt";
	rename -uid "4CE826C0-4C0F-69EB-00D2-2BA475C935FE";
createNode transform -n "leg_03_l_ikfk_srt" -p "leg_02_l_ikfk_srt";
	rename -uid "AFEF2A59-4980-2ADD-AB06-83920D27E651";
createNode transform -n "leg_l_extra" -p "leg_l_module";
	rename -uid "10412251-409B-30A2-9F66-F1A9667F250D";
createNode transform -n "clavicle_r_module" -p "rig_grp";
	rename -uid "DFCC57CC-415D-C25A-624E-EC9D1F395750";
	addAttr -ci true -sn "ik" -ln "ik" -nn "IK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "fk" -ln "fk" -nn "FK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "ikfk" -ln "ikfk" -nn "IKFK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "extra" -ln "extra" -nn "EXTRA" -dv 1 -min 0 -max 1 -at "bool";
	setAttr -cb on ".ik";
	setAttr -cb on ".fk";
	setAttr -cb on ".ikfk";
	setAttr -cb on ".extra";
createNode transform -n "clavicle_r_ik" -p "clavicle_r_module";
	rename -uid "7B6FAA76-4698-8385-4331-03A9E73D6D2F";
createNode transform -n "clavicle_r_fk" -p "clavicle_r_module";
	rename -uid "5683A616-47DD-3F59-7DB0-89AA2BA54A93";
createNode transform -n "clavicle_r_ctrl_zero" -p "clavicle_r_fk";
	rename -uid "0548A0FF-40ED-EB09-8615-ADAAB03691FD";
createNode transform -n "clavicle_r_ctrl" -p "clavicle_r_ctrl_zero";
	rename -uid "00092FE2-472A-5205-4C7C-8A9407DDC28B";
	addAttr -ci true -sn "matrix_constraint_clavicle_r_ctrl_to_upperarm_r_fk_ctrl_zero_srt_cnst" 
		-ln "matrix_constraint_clavicle_r_ctrl_to_upperarm_r_fk_ctrl_zero_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_clavicle_r_ctrl_to_arm_01_r_ik_jnt_srt_cnst" 
		-ln "matrix_constraint_clavicle_r_ctrl_to_arm_01_r_ik_jnt_srt_cnst" -dt "string";
	setAttr -l on -k off ".v";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr ".matrix_constraint_clavicle_r_ctrl_to_upperarm_r_fk_ctrl_zero_srt_cnst" 
		-type "string" "{'type': 'matrix_constraint', 'attributes': ['clavicle_r_ctrl', 'upperarm_r_fk_ctrl_zero', False, 'srt', True], 'nodes': ['clavicle_r_cnst_mm1', 'clavicle_r_cnst_dmm1']}";
	setAttr ".matrix_constraint_clavicle_r_ctrl_to_arm_01_r_ik_jnt_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['clavicle_r_ctrl', 'arm_01_r_ik_jnt', False, 'srt', True], 'nodes': ['clavicle_r_cnst_mm3', 'clavicle_r_cnst_dmm3', 'clavicle_r_jo_cnst_mm', 'clavicle_r_jo_cnst_dmm']}";
createNode nurbsCurve -n "clavicle_r_ctrlShape" -p "clavicle_r_ctrl";
	rename -uid "A1739086-4D2B-38E7-0979-0191A0BF4677";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".ls" 4;
	setAttr ".cc" -type "nurbsCurve" 
		1 7 0 no 3
		8 0 1 2 3 4 5 6 7
		8
		8 2.5 10
		15.5 2.5 10
		15.5 5 10
		20.5 0 10
		15.5 -5 10
		15.5 -2.5 10
		8 -2.5 10
		8 2.5 10
		;
createNode transform -n "clavicle_r_ikfk" -p "clavicle_r_module";
	rename -uid "25122A84-43E5-A3B1-8A64-BF8B56E09650";
createNode transform -n "clavicle_r_extra" -p "clavicle_r_module";
	rename -uid "05EC1146-4F21-D9D0-77E1-BB97C740C32D";
createNode transform -n "clavicle_l_module" -p "rig_grp";
	rename -uid "66F76187-4CD1-DA4D-2046-6B9DEAAF08D2";
	addAttr -ci true -sn "ik" -ln "ik" -nn "IK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "fk" -ln "fk" -nn "FK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "ikfk" -ln "ikfk" -nn "IKFK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "extra" -ln "extra" -nn "EXTRA" -dv 1 -min 0 -max 1 -at "bool";
	setAttr -cb on ".ik";
	setAttr -cb on ".fk";
	setAttr -cb on ".ikfk";
	setAttr -cb on ".extra";
createNode transform -n "clavicle_l_ik" -p "clavicle_l_module";
	rename -uid "0CDA95B3-421F-0707-267A-A8B1C696CCB3";
createNode transform -n "clavicle_l_fk" -p "clavicle_l_module";
	rename -uid "EC6BCC75-415D-0A9B-0643-1C9C2912A4DB";
createNode transform -n "clavicle_l_ctrl_zero" -p "clavicle_l_fk";
	rename -uid "D1E1A1CC-4D05-63E8-7375-AAA006EBFCB0";
createNode transform -n "clavicle_l_ctrl" -p "clavicle_l_ctrl_zero";
	rename -uid "17E8F03B-441D-A229-8792-D3823210ADD0";
	addAttr -ci true -sn "matrix_constraint_clavicle_l_ctrl_to_upperarm_l_fk_ctrl_zero_srt_cnst" 
		-ln "matrix_constraint_clavicle_l_ctrl_to_upperarm_l_fk_ctrl_zero_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_clavicle_l_ctrl_to_arm_01_l_ik_jnt_srt_cnst" 
		-ln "matrix_constraint_clavicle_l_ctrl_to_arm_01_l_ik_jnt_srt_cnst" -dt "string";
	setAttr -l on -k off ".v";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr ".matrix_constraint_clavicle_l_ctrl_to_upperarm_l_fk_ctrl_zero_srt_cnst" 
		-type "string" "{'type': 'matrix_constraint', 'attributes': ['clavicle_l_ctrl', 'upperarm_l_fk_ctrl_zero', False, 'srt', True], 'nodes': ['clavicle_l_cnst_mm1', 'clavicle_l_cnst_dmm1']}";
	setAttr ".matrix_constraint_clavicle_l_ctrl_to_arm_01_l_ik_jnt_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['clavicle_l_ctrl', 'arm_01_l_ik_jnt', False, 'srt', True], 'nodes': ['clavicle_l_cnst_mm3', 'clavicle_l_cnst_dmm3', 'clavicle_l_jo_cnst_mm', 'clavicle_l_jo_cnst_dmm']}";
createNode nurbsCurve -n "clavicle_l_ctrlShape" -p "clavicle_l_ctrl";
	rename -uid "9E607E66-419B-DB22-CA08-759C8C2EB148";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".ls" 4;
	setAttr ".cc" -type "nurbsCurve" 
		1 7 0 no 3
		8 0 1 2 3 4 5 6 7
		8
		8 2.5 10
		15.5 2.5 10
		15.5 5 10
		20.5 0 10
		15.5 -5 10
		15.5 -2.5 10
		8 -2.5 10
		8 2.5 10
		;
createNode transform -n "clavicle_l_ikfk" -p "clavicle_l_module";
	rename -uid "AC896B39-4147-1FCE-A523-5BA2676B74BB";
createNode transform -n "clavicle_l_extra" -p "clavicle_l_module";
	rename -uid "3AA75C9E-48AF-2D06-36AB-DEB640C94B68";
createNode transform -n "arm_r_module" -p "rig_grp";
	rename -uid "F2076E0A-4539-E868-4ACF-75828727DE09";
	addAttr -ci true -sn "ik" -ln "ik" -nn "IK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "fk" -ln "fk" -nn "FK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "ikfk" -ln "ikfk" -nn "IKFK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "extra" -ln "extra" -nn "EXTRA" -dv 1 -min 0 -max 1 -at "bool";
	setAttr -cb on ".ik";
	setAttr -cb on ".fk";
	setAttr -cb on ".ikfk";
	setAttr -cb on ".extra";
createNode transform -n "arm_r_ik" -p "arm_r_module";
	rename -uid "0DEC47FA-40AB-B19E-A71D-08AB7BD56D03";
createNode transform -n "wrist_r_ik_srt_zero" -p "arm_r_ik";
	rename -uid "0A80315A-41F2-4BEA-71F3-E5842B82A815";
	setAttr ".v" no;
createNode transform -n "wrist_r_ik_srt" -p "wrist_r_ik_srt_zero";
	rename -uid "ED792B01-4DCC-3233-B81B-0E9D8DD39950";
createNode ikHandle -n "arm_r_ik_ikh" -p "wrist_r_ik_srt";
	rename -uid "95FDDA2C-459F-1667-EBD3-F2A66EB2ADF5";
	setAttr ".t" -type "double3" 7.1054273576010019e-15 -7.1054273576010019e-15 -4.2632564145606011e-14 ;
	setAttr ".r" -type "double3" -116.86000753934781 -32.690151473276885 34.714732042479383 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000004 1.0000000000000002 ;
	setAttr ".roc" yes;
createNode poleVectorConstraint -n "arm_r_ik_ikh_pvcns" -p "arm_r_ik_ikh";
	rename -uid "8BEE33C4-48E9-5B8E-6F98-5B89AF2BF348";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "arm_r_pv_ik_ctrlW0" -dv 1 -min 0 
		-at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".rst" -type "double3" -6.6381468293538148 -63.367942625248574 -7.1054273576010019e-13 ;
	setAttr -k on ".w0";
createNode transform -n "arm_03_r_ik_stretch_end_srt" -p "wrist_r_ik_srt";
	rename -uid "EC8434DA-4F8E-3CA9-057E-1CBF6540EC7C";
	setAttr ".t" -type "double3" 7.1054273576010019e-15 -7.1054273576010019e-15 -4.2632564145606011e-14 ;
	setAttr ".r" -type "double3" -116.86000753934781 -32.690151473276885 34.714732042479383 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000004 1.0000000000000002 ;
createNode transform -n "arm_r_pv_ik_ctrl_zero" -p "arm_r_ik";
	rename -uid "EA05108A-4967-A269-B039-46A9AC284395";
createNode transform -n "arm_r_pv_ik_ctrl_spc" -p "arm_r_pv_ik_ctrl_zero";
	rename -uid "3B472DC2-4DFD-C3D6-E7D5-DF920CAAA829";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['arm_r_pv_ik_ctrl_spc', ['clavicle_r_ctrl', 'body_ctrl', 'main_space', 'hand_01_r_ik_srt'], ['clavicle', 'body', 'global', 'hand'], 'arm_r_pv_ik_ctrl', False, True, False], 'nodes': ['arm_r_pv_ik_ctrl_space_dmm', 'arm_r_pv_ik_ctrl_space_blm', 'arm_r_pv_ik_ctrl_clavicle_space', 'arm_r_pv_ik_ctrl_body_space', 'arm_r_pv_ik_ctrl_global_space', 'arm_r_pv_ik_ctrl_hand_space']}";
createNode transform -n "arm_r_pv_ik_ctrl" -p "arm_r_pv_ik_ctrl_spc";
	rename -uid "89BAECBD-4344-93CF-8016-FBB7D6706154";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "clavicle" -ln "clavicle" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body" -ln "body" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global" -ln "global" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "hand" -ln "hand" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "stretch" -ln "stretch" -dv 1 -min 0 -max 1 -at "float";
	addAttr -ci true -sn "upperLength" -ln "upperLength" -dv 1 -min 0.001 -at "float";
	addAttr -ci true -sn "lowerLength" -ln "lowerLength" -dv 1 -min 0.001 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".clavicle";
	setAttr -k on ".body";
	setAttr -k on ".global";
	setAttr -k on ".hand";
	setAttr -k on ".stretch";
	setAttr -k on ".upperLength";
	setAttr -k on ".lowerLength";
createNode nurbsCurve -n "arm_r_pv_ik_ctrlShape" -p "arm_r_pv_ik_ctrl";
	rename -uid "D629C925-46C0-A692-084D-C9A12B127A35";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".ls" 5;
	setAttr ".cc" -type "nurbsCurve" 
		1 13 0 no 3
		14 0 1 2 3 4 5 6 7 8 9 10 11 12 13
		14
		0 0 4
		4 0 0
		0 0 -4
		-4 0 0
		0 0 4
		0 4 0
		0 0 -4
		0 -4 0
		0 0 4
		0 4 0
		4 0 0
		0 -4 0
		-4 0 0
		0 4 0
		;
createNode transform -n "arm_r_pv_ik_ctrl_clavicle_space" -p "arm_r_pv_ik_ctrl_zero";
	rename -uid "40252F0C-4FEC-909E-02F8-E08ADD9E2E52";
createNode transform -n "arm_r_pv_ik_ctrl_body_space" -p "arm_r_pv_ik_ctrl_zero";
	rename -uid "2B65E0A9-45F2-28A4-6FEA-BE87BC9E072E";
createNode transform -n "arm_r_pv_ik_ctrl_global_space" -p "arm_r_pv_ik_ctrl_zero";
	rename -uid "47107162-4C8D-8356-DE86-D995293E2E4F";
createNode transform -n "arm_r_pv_ik_ctrl_hand_space" -p "arm_r_pv_ik_ctrl_zero";
	rename -uid "36E4453F-46F0-ABC1-DF19-B3BF7B667436";
createNode parentConstraint -n "arm_r_pv_ik_ctrl_zero_cns" -p "arm_r_pv_ik_ctrl_zero";
	rename -uid "93256382-485D-4D30-BF4B-E5927E13CDBE";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".tg[0].tot" -type "double3" -51.963587537224626 146.8091101506601 -55.233784506405918 ;
	setAttr ".tg[0].tor" -type "double3" 90 0 180 ;
	setAttr ".lr" -type "double3" 90 0 180 ;
	setAttr ".rst" -type "double3" -51.963587537224626 146.8091101506601 -55.233784506405918 ;
	setAttr ".rsrr" -type "double3" 90 0 180 ;
	setAttr -k on ".w0";
createNode scaleConstraint -n "arm_r_pv_ik_ctrl_zero_scns" -p "arm_r_pv_ik_ctrl_zero";
	rename -uid "F4CA4088-4B26-5FE4-9693-CDB5F2A226DA";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".o" -type "double3" 1 -1 1 ;
	setAttr -k on ".w0";
createNode joint -n "arm_01_r_ik_jnt" -p "arm_r_ik";
	rename -uid "1DF24B00-4EE3-779B-29CF-9C8132522577";
	setAttr ".jo" -type "double3" 113.16417521156357 -14.839759409060221 29.475889003245747 ;
	setAttr ".ds" 2;
createNode joint -n "arm_02_r_ik_jnt" -p "arm_01_r_ik_jnt";
	rename -uid "51FBC342-4ABB-E12F-EF2E-5D817E1EE3A4";
	setAttr ".r" -type "double3" -8.9014668796039669e-21 5.1849249943835685e-21 -2.7163421529532422e-06 ;
	setAttr ".jo" -type "double3" 0 0 -35.492990099066347 ;
	setAttr ".ds" 2;
createNode joint -n "arm_03_r_ik_jnt" -p "arm_02_r_ik_jnt";
	rename -uid "C68C4756-47B9-BC88-6DA5-20B90B7C893C";
	setAttr ".ds" 2;
createNode ikEffector -n "arm_r_ik_eff" -p "arm_02_r_ik_jnt";
	rename -uid "3C8CFD31-4E59-70AA-25BF-78A3BC37A214";
	setAttr ".v" no;
	setAttr ".hd" yes;
createNode transform -n "arm_01_r_ik_stretch_srt" -p "arm_r_ik";
	rename -uid "8D3FDC20-4D4A-7393-05DD-34A4EA771D13";
createNode transform -n "arm_r_fk" -p "arm_r_module";
	rename -uid "66D0D644-44F8-EC5D-3D34-118B29E56636";
createNode transform -n "upperarm_r_fk_ctrl_zero" -p "arm_r_fk";
	rename -uid "64F17EB9-4E53-7C87-A29D-55AF501152BE";
createNode transform -n "upperarm_r_fk_ctrl_spc" -p "upperarm_r_fk_ctrl_zero";
	rename -uid "8C737E90-4FF3-9BCA-EC46-2DBE8A9EEB1C";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['upperarm_r_fk_ctrl_spc', ['clavicle_r_ctrl', 'body_ctrl', 'main_space'], ['clavicle', 'body', 'global'], 'upperarm_r_fk_ctrl', True, True, False], 'nodes': ['upperarm_r_fk_ctrl_space_translate_dmm', 'upperarm_r_fk_ctrl_space_rotate_dmm', 'upperarm_r_fk_ctrl_space_translate_blm', 'upperarm_r_fk_ctrl_space_rotate_blm', 'upperarm_r_fk_ctrl_clavicle_space', 'upperarm_r_fk_ctrl_body_space', 'upperarm_r_fk_ctrl_global_space']}";
createNode transform -n "upperarm_r_fk_ctrl" -p "upperarm_r_fk_ctrl_spc";
	rename -uid "376B9612-4D39-6136-51F5-0885D600E979";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "clavicle_translate" -ln "clavicle_translate" -min 0 -max 1 
		-at "float";
	addAttr -ci true -sn "clavicle_rotate" -ln "clavicle_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body_translate" -ln "body_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body_rotate" -ln "body_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_translate" -ln "global_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_rotate" -ln "global_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "length" -ln "length" -dv 1 -min 0.001 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".clavicle_translate";
	setAttr -k on ".clavicle_rotate";
	setAttr -k on ".body_translate";
	setAttr -k on ".body_rotate";
	setAttr -k on ".global_translate";
	setAttr -k on ".global_rotate";
	setAttr -k on ".length";
createNode nurbsCurve -n "upperarm_r_fk_ctrlShape" -p "upperarm_r_fk_ctrl";
	rename -uid "EB199126-457B-B6A0-2462-38ACEB78A382";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		7.3478807948841188e-16 -12 7.3478807948841188e-16
		6.7885566737262021e-16 -11.08655439013544 -4.5922011883810772
		5.1957363374129592e-16 -8.4852813742385695 -8.4852813742385713
		2.8119122431957785e-16 -4.5922011883810772 -11.08655439013544
		-3.6585070926957735e-32 5.9747955006177597e-16 -12
		-2.8119122431957795e-16 4.592201188381078 -11.08655439013544
		-5.1957363374129612e-16 8.4852813742385713 -8.4852813742385695
		-6.788556673726203e-16 11.086554390135442 -4.5922011883810763
		-7.3478807948841188e-16 12 1.2636133648368699e-15
		-6.7885566737262021e-16 11.08655439013544 4.5922011883810789
		-5.1957363374129582e-16 8.4852813742385678 8.4852813742385713
		-2.8119122431957771e-16 4.5922011883810745 11.086554390135442
		1.5895186753717791e-31 -2.5958809943870575e-15 12
		2.8119122431957805e-16 -4.5922011883810798 11.08655439013544
		5.1957363374129612e-16 -8.4852813742385713 8.4852813742385678
		6.7885566737262021e-16 -11.08655439013544 4.5922011883810736
		7.3478807948841178e-16 -11.999999999999996 -3.928148623937245e-15
		;
createNode transform -n "lowerarm_r_fk_ctrl_zero" -p "upperarm_r_fk_ctrl";
	rename -uid "D769FC1B-4A8D-81C2-E3D5-DABCCCD7E8E8";
	setAttr ".r" -type "double3" 0 0 -35.492990099066382 ;
	setAttr ".s" -type "double3" 1.0000000000000009 1 0.99999999999999822 ;
createNode transform -n "lowerarm_r_fk_ctrl" -p "lowerarm_r_fk_ctrl_zero";
	rename -uid "114A3DAF-4022-519D-0D5F-598E81F288BA";
	addAttr -ci true -sn "length" -ln "length" -dv 1 -min 0.001 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -k on ".length";
createNode nurbsCurve -n "lowerarm_r_fk_ctrlShape" -p "lowerarm_r_fk_ctrl";
	rename -uid "A33B203D-4896-D114-E52F-3386720D60F8";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		4.8985871965894128e-16 -8 4.8985871965894128e-16
		4.525704449150801e-16 -7.3910362600902939 -3.0614674589207178
		3.4638242249419727e-16 -5.6568542494923797 -5.6568542494923806
		1.8746081621305189e-16 -3.0614674589207178 -7.3910362600902939
		-2.439004728463849e-32 3.9831970004118395e-16 -8
		-1.8746081621305197e-16 3.0614674589207187 -7.3910362600902939
		-3.4638242249419741e-16 5.6568542494923815 -5.6568542494923797
		-4.525704449150802e-16 7.3910362600902948 -3.0614674589207174
		-4.8985871965894128e-16 8 8.4240890989124657e-16
		-4.525704449150801e-16 7.391036260090293 3.0614674589207191
		-3.4638242249419722e-16 5.6568542494923788 5.6568542494923815
		-1.8746081621305182e-16 3.0614674589207165 7.3910362600902948
		1.0596791169145194e-31 -1.7305873295913717e-15 8
		1.8746081621305204e-16 -3.06146745892072 7.391036260090293
		3.4638242249419741e-16 -5.6568542494923815 5.6568542494923779
		4.525704449150801e-16 -7.3910362600902939 3.0614674589207156
		4.8985871965894118e-16 -7.9999999999999982 -2.6187657492914969e-15
		;
createNode transform -n "wrist_r_fk_srt_zero" -p "lowerarm_r_fk_ctrl";
	rename -uid "C142241C-4938-BBCC-140A-0B8C6B2F26CA";
	setAttr ".s" -type "double3" 0.99999999999999978 0.99999999999999978 0.99999999999999989 ;
createNode transform -n "wrist_r_fk_srt" -p "wrist_r_fk_srt_zero";
	rename -uid "77853B4A-4F3A-84EA-ADD6-72A2A31E2EA1";
createNode transform -n "upperarm_r_fk_ctrl_clavicle_space" -p "upperarm_r_fk_ctrl_zero";
	rename -uid "C596D6C8-4B44-90F5-6CAA-439494CBA752";
	setAttr ".s" -type "double3" 0.99999999999999989 1 0.99999999999999989 ;
createNode transform -n "upperarm_r_fk_ctrl_body_space" -p "upperarm_r_fk_ctrl_zero";
	rename -uid "C30D33DE-4B54-D623-AAE5-B982F73B8B5E";
	setAttr ".s" -type "double3" 0.99999999999999989 1 0.99999999999999989 ;
createNode transform -n "upperarm_r_fk_ctrl_global_space" -p "upperarm_r_fk_ctrl_zero";
	rename -uid "1DD228C1-47EA-B719-8F82-08B57E28CF50";
	setAttr ".s" -type "double3" 0.99999999999999989 1 0.99999999999999989 ;
createNode transform -n "arm_r_ikfk" -p "arm_r_module";
	rename -uid "D575786C-478C-11AE-6090-4CB065991EAE";
createNode transform -n "arm_01_r_fk_srt" -p "arm_r_ikfk";
	rename -uid "30F013D7-4EF4-284D-06B8-0188D5C48009";
createNode transform -n "arm_02_r_fk_srt" -p "arm_01_r_fk_srt";
	rename -uid "55C45CE5-4C09-B5DF-F936-61A21326D72D";
createNode transform -n "arm_03_r_fk_srt" -p "arm_02_r_fk_srt";
	rename -uid "6031A084-42C2-DED4-E109-76A6501B2BC3";
createNode transform -n "arm_01_r_ik_srt" -p "arm_r_ikfk";
	rename -uid "7355AD56-4F3E-DB26-803D-AD8D83079FD5";
createNode transform -n "arm_02_r_ik_srt" -p "arm_01_r_ik_srt";
	rename -uid "59CB0FF6-4F32-CA6E-87B8-9EA7DA69C589";
createNode transform -n "arm_03_r_ik_srt" -p "arm_02_r_ik_srt";
	rename -uid "198779BB-4E92-FE88-6EA5-4785C3B12CF0";
createNode transform -n "arm_01_r_ikfk_srt" -p "arm_r_ikfk";
	rename -uid "CFF6D91F-47AA-9797-48D1-09BB602508B1";
createNode transform -n "arm_02_r_ikfk_srt" -p "arm_01_r_ikfk_srt";
	rename -uid "2EF87041-4068-A115-740F-0B970B086DD0";
createNode transform -n "arm_03_r_ikfk_srt" -p "arm_02_r_ikfk_srt";
	rename -uid "37D7B2A8-41E9-64F6-7DAF-31918624B25A";
createNode transform -n "arm_r_extra" -p "arm_r_module";
	rename -uid "85A9EC42-4566-2067-3D3A-D89FD9087EAE";
createNode transform -n "arm_l_module" -p "rig_grp";
	rename -uid "EF40ED5D-40C4-C52D-007C-23939245BB2F";
	addAttr -ci true -sn "ik" -ln "ik" -nn "IK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "fk" -ln "fk" -nn "FK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "ikfk" -ln "ikfk" -nn "IKFK" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "extra" -ln "extra" -nn "EXTRA" -dv 1 -min 0 -max 1 -at "bool";
	setAttr -cb on ".ik";
	setAttr -cb on ".fk";
	setAttr -cb on ".ikfk";
	setAttr -cb on ".extra";
createNode transform -n "arm_l_ik" -p "arm_l_module";
	rename -uid "F1597FEC-4958-1DCD-938A-6F823DEE84B9";
createNode transform -n "wrist_l_ik_srt_zero" -p "arm_l_ik";
	rename -uid "2EFDFC05-4EAE-BACC-054C-D997049EA3E8";
	setAttr ".v" no;
createNode transform -n "wrist_l_ik_srt" -p "wrist_l_ik_srt_zero";
	rename -uid "13670CFF-4C8E-D1C6-1E1D-60A2098E3A2B";
createNode ikHandle -n "arm_l_ik_ikh" -p "wrist_l_ik_srt";
	rename -uid "1D142D42-4192-F619-3920-9ABD01F55851";
	setAttr ".t" -type "double3" 1.4210854715202004e-14 0 -5.6843418860808015e-14 ;
	setAttr ".r" -type "double3" 63.139992460652188 -32.690151473276885 34.714732042479383 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000004 1.0000000000000002 ;
	setAttr ".roc" yes;
createNode poleVectorConstraint -n "arm_l_ik_ikh_pvcns" -p "arm_l_ik_ikh";
	rename -uid "F17125EE-4AA9-5014-D149-BB85CBEFDE14";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "arm_l_pv_ik_ctrlW0" -dv 1 -min 0 
		-at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".rst" -type "double3" 6.6381468293538148 63.367942625248574 7.1054273576010019e-13 ;
	setAttr -k on ".w0";
createNode transform -n "arm_03_l_ik_stretch_end_srt" -p "wrist_l_ik_srt";
	rename -uid "18F023ED-458C-F2A5-6621-8A86104B6EAE";
	setAttr ".t" -type "double3" 1.4210854715202004e-14 0 -5.6843418860808015e-14 ;
	setAttr ".r" -type "double3" 63.139992460652188 -32.690151473276885 34.714732042479383 ;
	setAttr ".s" -type "double3" 1.0000000000000002 1.0000000000000004 1.0000000000000004 ;
createNode transform -n "arm_l_pv_ik_ctrl_zero" -p "arm_l_ik";
	rename -uid "DB295037-43F5-041B-B24E-0CB9BC5D5914";
createNode transform -n "arm_l_pv_ik_ctrl_spc" -p "arm_l_pv_ik_ctrl_zero";
	rename -uid "32A2B130-4B8A-07A1-9A93-BDA97FCE46F4";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['arm_l_pv_ik_ctrl_spc', ['clavicle_l_ctrl', 'body_ctrl', 'main_space', 'hand_01_l_ik_srt'], ['clavicle', 'body', 'global', 'hand'], 'arm_l_pv_ik_ctrl', False, True, False], 'nodes': ['arm_l_pv_ik_ctrl_space_dmm', 'arm_l_pv_ik_ctrl_space_blm', 'arm_l_pv_ik_ctrl_clavicle_space', 'arm_l_pv_ik_ctrl_body_space', 'arm_l_pv_ik_ctrl_global_space', 'arm_l_pv_ik_ctrl_hand_space']}";
createNode transform -n "arm_l_pv_ik_ctrl" -p "arm_l_pv_ik_ctrl_spc";
	rename -uid "5D912E9E-4982-2CC1-1C1A-CC9A24F3FAD4";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "clavicle" -ln "clavicle" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body" -ln "body" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global" -ln "global" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "hand" -ln "hand" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "stretch" -ln "stretch" -dv 1 -min 0 -max 1 -at "float";
	addAttr -ci true -sn "upperLength" -ln "upperLength" -dv 1 -min 0.001 -at "float";
	addAttr -ci true -sn "lowerLength" -ln "lowerLength" -dv 1 -min 0.001 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".clavicle";
	setAttr -k on ".body";
	setAttr -k on ".global";
	setAttr -k on ".hand";
	setAttr -k on ".stretch";
	setAttr -k on ".upperLength";
	setAttr -k on ".lowerLength";
createNode nurbsCurve -n "arm_l_pv_ik_ctrlShape" -p "arm_l_pv_ik_ctrl";
	rename -uid "54F9F793-45F2-5540-13C6-C49457F34B54";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".ls" 5;
	setAttr ".cc" -type "nurbsCurve" 
		1 13 0 no 3
		14 0 1 2 3 4 5 6 7 8 9 10 11 12 13
		14
		0 0 4
		4 0 0
		0 0 -4
		-4 0 0
		0 0 4
		0 4 0
		0 0 -4
		0 -4 0
		0 0 4
		0 4 0
		4 0 0
		0 -4 0
		-4 0 0
		0 4 0
		;
createNode transform -n "arm_l_pv_ik_ctrl_clavicle_space" -p "arm_l_pv_ik_ctrl_zero";
	rename -uid "8B851403-4F4C-9FCB-D41C-B88E10477106";
createNode transform -n "arm_l_pv_ik_ctrl_body_space" -p "arm_l_pv_ik_ctrl_zero";
	rename -uid "0355EB1E-400F-1C33-94F4-E5B2466FF358";
createNode transform -n "arm_l_pv_ik_ctrl_global_space" -p "arm_l_pv_ik_ctrl_zero";
	rename -uid "6B57E41B-46FE-5212-662D-B290F5916BFA";
createNode transform -n "arm_l_pv_ik_ctrl_hand_space" -p "arm_l_pv_ik_ctrl_zero";
	rename -uid "C14CF2AF-4348-933D-5963-F09AE2BEFA3D";
createNode parentConstraint -n "arm_l_pv_ik_ctrl_zero_cns" -p "arm_l_pv_ik_ctrl_zero";
	rename -uid "DF270FD2-4518-4C69-DA11-6C9EAFC05884";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr ".tg[0].tot" -type "double3" 51.963587537224626 146.8091101506601 -55.233784506405918 ;
	setAttr ".tg[0].tor" -type "double3" -90 0 0 ;
	setAttr ".lr" -type "double3" -90 0 0 ;
	setAttr ".rst" -type "double3" 51.963587537224626 146.8091101506601 -55.233784506405918 ;
	setAttr ".rsrr" -type "double3" -90 0 0 ;
	setAttr -k on ".w0";
createNode scaleConstraint -n "arm_l_pv_ik_ctrl_zero_scns" -p "arm_l_pv_ik_ctrl_zero";
	rename -uid "49A441AA-4865-49DC-AB5B-3E80CD2E760C";
	addAttr -dcb 0 -ci true -k true -sn "w0" -ln "main_spaceW0" -dv 1 -min 0 -at "double";
	setAttr -k on ".nds";
	setAttr -k off ".v";
	setAttr -k off ".tx";
	setAttr -k off ".ty";
	setAttr -k off ".tz";
	setAttr -k off ".rx";
	setAttr -k off ".ry";
	setAttr -k off ".rz";
	setAttr -k off ".sx";
	setAttr -k off ".sy";
	setAttr -k off ".sz";
	setAttr ".erp" yes;
	setAttr -k on ".w0";
createNode joint -n "arm_01_l_ik_jnt" -p "arm_l_ik";
	rename -uid "7F1CFF3E-47B6-2BDD-5EB9-C893E9F1D557";
	setAttr ".jo" -type "double3" -66.835824788436398 14.839759409060228 -29.475889003245765 ;
	setAttr ".ds" 2;
createNode joint -n "arm_02_l_ik_jnt" -p "arm_01_l_ik_jnt";
	rename -uid "8F75B562-4892-C5AB-61DA-B0B7F7FAE065";
	setAttr ".r" -type "double3" -2.0770089753764796e-20 3.1558696013782369e-20 -2.716342201083718e-06 ;
	setAttr ".jo" -type "double3" 0 0 -35.492990099066347 ;
	setAttr ".ds" 2;
createNode joint -n "arm_03_l_ik_jnt" -p "arm_02_l_ik_jnt";
	rename -uid "CFDE6A5D-4460-7667-3A2E-1EA7ED60F71D";
	setAttr ".ds" 2;
createNode ikEffector -n "arm_l_ik_eff" -p "arm_02_l_ik_jnt";
	rename -uid "51A7CED2-4E07-66FE-539C-78ABCE629273";
	setAttr ".v" no;
	setAttr ".hd" yes;
createNode transform -n "arm_01_l_ik_stretch_srt" -p "arm_l_ik";
	rename -uid "25AAEC07-42CB-B527-2489-E7A18A5707A1";
createNode transform -n "arm_l_fk" -p "arm_l_module";
	rename -uid "40A5DFBD-45DD-F22D-0E8F-E280A0141D84";
createNode transform -n "upperarm_l_fk_ctrl_zero" -p "arm_l_fk";
	rename -uid "1A5C60E9-4184-8640-F5F9-AF9AAAF37E7D";
createNode transform -n "upperarm_l_fk_ctrl_spc" -p "upperarm_l_fk_ctrl_zero";
	rename -uid "37B78845-4C3C-6DED-B6E0-0BB17800A943";
	addAttr -ci true -sn "space_dict" -ln "space_dict" -dt "string";
	setAttr ".space_dict" -type "string" "{'type': 'space', 'attributes': ['upperarm_l_fk_ctrl_spc', ['clavicle_l_ctrl', 'body_ctrl', 'main_space'], ['clavicle', 'body', 'global'], 'upperarm_l_fk_ctrl', True, True, False], 'nodes': ['upperarm_l_fk_ctrl_space_translate_dmm', 'upperarm_l_fk_ctrl_space_rotate_dmm', 'upperarm_l_fk_ctrl_space_translate_blm', 'upperarm_l_fk_ctrl_space_rotate_blm', 'upperarm_l_fk_ctrl_clavicle_space', 'upperarm_l_fk_ctrl_body_space', 'upperarm_l_fk_ctrl_global_space']}";
createNode transform -n "upperarm_l_fk_ctrl" -p "upperarm_l_fk_ctrl_spc";
	rename -uid "9B4C52FF-4926-7C2C-A504-3492E2C2DB85";
	addAttr -ci true -sn "SPACES" -ln "SPACES" -nn "_" -min 0 -max 0 -en "SPACES" -at "enum";
	addAttr -ci true -sn "clavicle_translate" -ln "clavicle_translate" -min 0 -max 1 
		-at "float";
	addAttr -ci true -sn "clavicle_rotate" -ln "clavicle_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body_translate" -ln "body_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "body_rotate" -ln "body_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_translate" -ln "global_translate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "global_rotate" -ln "global_rotate" -min 0 -max 1 -at "float";
	addAttr -ci true -sn "length" -ln "length" -dv 1 -min 0.001 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -l on -cb on ".SPACES";
	setAttr -k on ".clavicle_translate";
	setAttr -k on ".clavicle_rotate";
	setAttr -k on ".body_translate";
	setAttr -k on ".body_rotate";
	setAttr -k on ".global_translate";
	setAttr -k on ".global_rotate";
	setAttr -k on ".length";
createNode nurbsCurve -n "upperarm_l_fk_ctrlShape" -p "upperarm_l_fk_ctrl";
	rename -uid "FFE0FEF7-4375-7B82-EB18-CFB3E55A2EB4";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		7.3478807948841188e-16 -12 7.3478807948841188e-16
		6.7885566737262021e-16 -11.08655439013544 -4.5922011883810772
		5.1957363374129592e-16 -8.4852813742385695 -8.4852813742385713
		2.8119122431957785e-16 -4.5922011883810772 -11.08655439013544
		-3.6585070926957735e-32 5.9747955006177597e-16 -12
		-2.8119122431957795e-16 4.592201188381078 -11.08655439013544
		-5.1957363374129612e-16 8.4852813742385713 -8.4852813742385695
		-6.788556673726203e-16 11.086554390135442 -4.5922011883810763
		-7.3478807948841188e-16 12 1.2636133648368699e-15
		-6.7885566737262021e-16 11.08655439013544 4.5922011883810789
		-5.1957363374129582e-16 8.4852813742385678 8.4852813742385713
		-2.8119122431957771e-16 4.5922011883810745 11.086554390135442
		1.5895186753717791e-31 -2.5958809943870575e-15 12
		2.8119122431957805e-16 -4.5922011883810798 11.08655439013544
		5.1957363374129612e-16 -8.4852813742385713 8.4852813742385678
		6.7885566737262021e-16 -11.08655439013544 4.5922011883810736
		7.3478807948841178e-16 -11.999999999999996 -3.928148623937245e-15
		;
createNode transform -n "lowerarm_l_fk_ctrl_zero" -p "upperarm_l_fk_ctrl";
	rename -uid "94492F7F-47EF-F102-8746-4793E9C6C96B";
	setAttr ".r" -type "double3" 0 0 -35.492990099066418 ;
	setAttr ".s" -type "double3" 1.0000000000000009 1.0000000000000009 0.99999999999999667 ;
createNode transform -n "lowerarm_l_fk_ctrl" -p "lowerarm_l_fk_ctrl_zero";
	rename -uid "F419E887-42DA-179D-7366-EEBF8855BAEE";
	addAttr -ci true -sn "length" -ln "length" -dv 1 -min 0.001 -at "float";
	setAttr -l on -k off ".v";
	setAttr -l on -k off ".tx";
	setAttr -l on -k off ".ty";
	setAttr -l on -k off ".tz";
	setAttr -cb on ".ro";
	setAttr -l on -k off ".sx";
	setAttr -l on -k off ".sy";
	setAttr -l on -k off ".sz";
	setAttr -k on ".length";
createNode nurbsCurve -n "lowerarm_l_fk_ctrlShape" -p "lowerarm_l_fk_ctrl";
	rename -uid "8EB20042-4A60-80DB-FB7B-03B6282A3A32";
	setAttr -k off ".v";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".ls" 3;
	setAttr ".cc" -type "nurbsCurve" 
		1 16 0 no 3
		17 0 0.39018064403225655 0.78036128806451321 1.1705419320967698 1.5607225761290264
		 1.950903220161283 2.3410838641935396 2.731264508225796 3.1214451522580524 3.5116257962903088
		 3.9018064403225652 4.2919870843548216 4.6821677283870784 5.0723483724193352 5.4625290164515921
		 5.8527096604838489 6.2428903045161057
		17
		4.8985871965894128e-16 -8 4.8985871965894128e-16
		4.525704449150801e-16 -7.3910362600902939 -3.0614674589207178
		3.4638242249419727e-16 -5.6568542494923797 -5.6568542494923806
		1.8746081621305189e-16 -3.0614674589207178 -7.3910362600902939
		-2.439004728463849e-32 3.9831970004118395e-16 -8
		-1.8746081621305197e-16 3.0614674589207187 -7.3910362600902939
		-3.4638242249419741e-16 5.6568542494923815 -5.6568542494923797
		-4.525704449150802e-16 7.3910362600902948 -3.0614674589207174
		-4.8985871965894128e-16 8 8.4240890989124657e-16
		-4.525704449150801e-16 7.391036260090293 3.0614674589207191
		-3.4638242249419722e-16 5.6568542494923788 5.6568542494923815
		-1.8746081621305182e-16 3.0614674589207165 7.3910362600902948
		1.0596791169145194e-31 -1.7305873295913717e-15 8
		1.8746081621305204e-16 -3.06146745892072 7.391036260090293
		3.4638242249419741e-16 -5.6568542494923815 5.6568542494923779
		4.525704449150801e-16 -7.3910362600902939 3.0614674589207156
		4.8985871965894118e-16 -7.9999999999999982 -2.6187657492914969e-15
		;
createNode transform -n "wrist_l_fk_srt_zero" -p "lowerarm_l_fk_ctrl";
	rename -uid "5BA39B61-457C-48BA-A9FA-E98A98F84CD9";
createNode transform -n "wrist_l_fk_srt" -p "wrist_l_fk_srt_zero";
	rename -uid "27142D19-48CA-5056-465D-EABCAFE2F9C9";
createNode transform -n "upperarm_l_fk_ctrl_clavicle_space" -p "upperarm_l_fk_ctrl_zero";
	rename -uid "0AC7D39A-4889-36D8-BEBE-3E8BF554BEB5";
	setAttr ".s" -type "double3" 1 0.99999999999999989 1 ;
createNode transform -n "upperarm_l_fk_ctrl_body_space" -p "upperarm_l_fk_ctrl_zero";
	rename -uid "7E042C19-4EEF-B16D-80B0-28A11C4F19CD";
	setAttr ".s" -type "double3" 1 0.99999999999999989 1 ;
createNode transform -n "upperarm_l_fk_ctrl_global_space" -p "upperarm_l_fk_ctrl_zero";
	rename -uid "C2BEFDAC-44D3-588F-90B2-B59F461D4527";
	setAttr ".s" -type "double3" 1 0.99999999999999989 1 ;
createNode transform -n "arm_l_ikfk" -p "arm_l_module";
	rename -uid "CAEF80F7-41E4-2429-9052-A39DA133A704";
createNode transform -n "arm_01_l_fk_srt" -p "arm_l_ikfk";
	rename -uid "19935EE9-4534-2BAC-F8E3-04A5C0D7B5EC";
createNode transform -n "arm_02_l_fk_srt" -p "arm_01_l_fk_srt";
	rename -uid "28433AF7-4B44-05C7-F25B-1DBC754EDD33";
createNode transform -n "arm_03_l_fk_srt" -p "arm_02_l_fk_srt";
	rename -uid "0F90052D-4F52-7C69-2891-A18027CBDC1D";
createNode transform -n "arm_01_l_ik_srt" -p "arm_l_ikfk";
	rename -uid "E08F9696-49DF-21C2-2A74-1C95AA7EDA80";
createNode transform -n "arm_02_l_ik_srt" -p "arm_01_l_ik_srt";
	rename -uid "89CE3BB2-49C3-64F1-3DC3-89BD62B3D98D";
createNode transform -n "arm_03_l_ik_srt" -p "arm_02_l_ik_srt";
	rename -uid "876A3F25-40EC-397C-88A2-3496265E0BDA";
createNode transform -n "arm_01_l_ikfk_srt" -p "arm_l_ikfk";
	rename -uid "D4A364D8-476D-2D71-5D96-BBBDB71FCBF9";
createNode transform -n "arm_02_l_ikfk_srt" -p "arm_01_l_ikfk_srt";
	rename -uid "DE06337E-4746-7B71-0EC4-03AF3A3DCE08";
createNode transform -n "arm_03_l_ikfk_srt" -p "arm_02_l_ikfk_srt";
	rename -uid "9A401DB6-4A63-71FA-1E52-2B8EEEA12185";
createNode transform -n "arm_l_extra" -p "arm_l_module";
	rename -uid "FE47F08B-4E4F-0769-670C-1998F7D91C54";
createNode transform -n "global_ctrl";
	rename -uid "DFD617B1-4D9C-5E09-A494-F79F9C551BAD";
	addAttr -ci true -k true -sn "l_arm" -ln "l_arm" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "l_armReversed" -ln "l_armReversed" -min 0 -max 1 -at "bool";
	addAttr -ci true -k true -sn "r_arm" -ln "r_arm" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "r_armReversed" -ln "r_armReversed" -min 0 -max 1 -at "bool";
	addAttr -ci true -k true -sn "l_leg" -ln "l_leg" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "l_legReversed" -ln "l_legReversed" -min 0 -max 1 -at "bool";
	addAttr -ci true -k true -sn "r_leg" -ln "r_leg" -dv 1 -min 0 -max 1 -at "bool";
	addAttr -ci true -sn "r_legReversed" -ln "r_legReversed" -min 0 -max 1 -at "bool";
	setAttr -k on ".l_arm";
	setAttr -k on ".r_arm";
	setAttr -k on ".l_leg";
	setAttr -k on ".r_leg";
createNode transform -n "guides_grp";
	rename -uid "085C10A8-41CF-3A87-90ED-5FBDA20DA852";
createNode transform -n "clavicle_l_guide" -p "guides_grp";
	rename -uid "D9882468-4E20-84F6-DA16-F0B7FFFC9C3E";
	addAttr -ci true -sn "guideData" -ln "guideData" -dt "string";
	setAttr ".guideData" -type "string" "{\"module\": \"rigging.modules.limb.clavicle.Clavicle\", \"kwargs\": {\"name\": \"clavicle_l\", \"inputs\": {\"clavicle\": \"spine_03_ctrl\"}, \"parent\": \"rig_grp\"}, \"guide_options\": {}}";
createNode transform -n "clavicle_l_clavicle_guide" -p "clavicle_l_guide";
	rename -uid "C6DA2461-4836-A744-8D32-DBB7E75C30F3";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".t" -type "double3" 3 145 0 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "clavicle";
createNode locator -n "clavicle_l_clavicle_guideShape" -p "clavicle_l_clavicle_guide";
	rename -uid "E78F8349-46C7-4187-C45B-30BACB922FA3";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "clavicle_l_clavicle_end_guide" -p "clavicle_l_clavicle_guide";
	rename -uid "56AA7550-4383-19C8-89F7-508A9A365102";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 9;
	setAttr ".t" -type "double3" 12 1 -3 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "clavicle_end";
createNode locator -n "clavicle_l_clavicle_end_guideShape" -p "clavicle_l_clavicle_end_guide";
	rename -uid "24CAD586-4745-29FB-F118-FA890FA6F774";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 1.5 1.5 1.5 ;
createNode transform -n "clavicle_l_clavicle_end_guide_crv" -p "clavicle_l_guide";
	rename -uid "41993EC7-425A-96B5-F120-DCB199949D32";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape1" -p "clavicle_l_clavicle_end_guide_crv";
	rename -uid "BF43B5D8-4A69-EAB4-11CD-CBB6206156B4";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		3 145 0
		0 0 0
		;
createNode transform -n "arm_l_guide" -p "guides_grp";
	rename -uid "FCC21702-46A2-A3AA-9D18-6985FD759F53";
	addAttr -ci true -sn "guideData" -ln "guideData" -dt "string";
	setAttr ".guideData" -type "string" "{\"module\": \"rigging.modules.limb.limb.Limb\", \"kwargs\": {\"name\": \"arm_l\", \"fk_names\": [\"upperarm\", \"lowerarm\", \"wrist\"], \"inputs\": {\"input_fk\": \"clavicle_l_ctrl\", \"polevector\": \"main_space\", \"input_ik\": \"hand_01_l_ik_srt\"}, \"spaces\": {\"clavicle\": \"clavicle_l_ctrl\", \"body\": \"body_ctrl\", \"global\": \"main_space\", \"hand\": \"hand_01_l_ik_srt\"}, \"parent\": \"rig_grp\", \"ikfk\": \"global_ctrl.l_arm\", \"isLeg\": false, \"pv_distance\": 50.0, \"stretch\": true, \"ik_attr_obj\": null}, \"guide_options\": {}}";
createNode transform -n "arm_l_bone01_guide" -p "arm_l_guide";
	rename -uid "942A635C-42B9-3C10-A596-F292FD5F8074";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".t" -type "double3" 17 145 -2 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone01";
createNode locator -n "arm_l_bone01_guideShape" -p "arm_l_bone01_guide";
	rename -uid "EA820A23-469A-CB3F-CE78-F1B6AB1E8FC5";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "arm_l_bone02_guide" -p "arm_l_bone01_guide";
	rename -uid "60ED116C-41E9-9DD2-08F2-CE8076E3FE68";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".t" -type "double3" 23 -13 -7 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone02";
createNode locator -n "arm_l_bone02_guideShape" -p "arm_l_bone02_guide";
	rename -uid "3C20B56B-4003-61F1-AF45-E5B2F94010AF";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "arm_l_bone03_guide" -p "arm_l_bone02_guide";
	rename -uid "30D47E36-4895-B60D-7481-C5BEE655704F";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".t" -type "double3" 18 -17 8 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone03";
createNode locator -n "arm_l_bone03_guideShape" -p "arm_l_bone03_guide";
	rename -uid "D791AB73-413E-D2F7-5050-ED826E797B8C";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "arm_l_bone02_guide_crv" -p "arm_l_guide";
	rename -uid "8759A4AE-4192-CE09-5461-51BF32A77285";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape2" -p "arm_l_bone02_guide_crv";
	rename -uid "D9826733-49D1-6DB8-F3E7-439670EDD200";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		17 145 -2
		0 0 0
		;
createNode transform -n "arm_l_bone03_guide_crv" -p "arm_l_guide";
	rename -uid "C249EE1C-4535-7642-5634-A08BF82286A5";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape3" -p "arm_l_bone03_guide_crv";
	rename -uid "98ECC7CF-4B27-97D9-B03E-2E814399557E";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		44 145 -6
		0 0 0
		;
createNode transform -n "leg_l_guide" -p "guides_grp";
	rename -uid "62A4473A-4948-D447-1661-12A8A7BA3268";
	addAttr -ci true -sn "guideData" -ln "guideData" -dt "string";
	setAttr ".guideData" -type "string" "{\"module\": \"rigging.modules.limb.limb.Limb\", \"kwargs\": {\"name\": \"leg_l\", \"fk_names\": [\"upperleg\", \"lowerleg\", \"ankle\"], \"inputs\": {\"input_fk\": \"pelvis_ctrl\", \"polevector\": \"main_space\", \"input_ik\": \"foot_l_ik_ctrl\", \"input_footroll\": \"foot_l_ik_ctrl\"}, \"spaces\": {\"body\": \"body_ctrl\", \"global\": \"main_space\", \"foot\": \"foot_l_ik_ctrl\"}, \"parent\": \"rig_grp\", \"ikfk\": \"global_ctrl.l_leg\", \"isLeg\": true, \"pv_distance\": 50.0, \"stretch\": false, \"ik_attr_obj\": null}, \"guide_options\": {}}";
createNode transform -n "leg_l_bone01_guide" -p "leg_l_guide";
	rename -uid "95CB6797-4201-0D7B-27B4-17B037C56DE6";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".t" -type "double3" 10 95 0 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone01";
createNode locator -n "leg_l_bone01_guideShape" -p "leg_l_bone01_guide";
	rename -uid "1319F454-4D00-A974-84DF-498A7D1D730C";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "leg_l_bone02_guide" -p "leg_l_bone01_guide";
	rename -uid "F5DBC488-4260-CF9B-DF63-72A44F4FB7A9";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".t" -type "double3" 1 -43 6 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone02";
createNode locator -n "leg_l_bone02_guideShape" -p "leg_l_bone02_guide";
	rename -uid "A47439BD-4632-1D54-EB10-BE9439612E52";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "leg_l_bone03_guide" -p "leg_l_bone02_guide";
	rename -uid "EFD3488D-48CF-AAFC-DAD6-CBA8D90CCAC9";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 6;
	setAttr ".t" -type "double3" 1 -43 -9 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone03";
createNode locator -n "leg_l_bone03_guideShape" -p "leg_l_bone03_guide";
	rename -uid "4669DEAB-49EB-1280-085F-B0AE09036C2E";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "leg_l_bone02_guide_crv" -p "leg_l_guide";
	rename -uid "B7F88049-4074-6DDA-947B-5DB0B18A6CC8";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape4" -p "leg_l_bone02_guide_crv";
	rename -uid "D20EDDAA-4ED8-D641-40AE-7C94E5FC814C";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		10 95 0
		0 0 0
		;
createNode transform -n "leg_l_bone03_guide_crv" -p "leg_l_guide";
	rename -uid "586F8444-4BDF-B6EF-60D5-7FBEF6FAB66D";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape5" -p "leg_l_bone03_guide_crv";
	rename -uid "C497A146-445C-CFC5-3F3D-9A990D76BD70";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		10 52 4
		0 0 0
		;
createNode transform -n "clavicle_r_guide" -p "guides_grp";
	rename -uid "43286D17-496A-3FAA-68F3-DABD4263C411";
	addAttr -ci true -sn "guideData" -ln "guideData" -dt "string";
	setAttr ".guideData" -type "string" "{\"module\": \"rigging.modules.limb.clavicle.Clavicle\", \"kwargs\": {\"name\": \"clavicle_r\", \"inputs\": {\"clavicle\": \"spine_03_ctrl\"}, \"parent\": \"rig_grp\"}, \"guide_options\": {}}";
createNode transform -n "clavicle_r_clavicle_guide" -p "clavicle_r_guide";
	rename -uid "FBE44BBE-44B8-871B-0B75-02B6CA86CA36";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".t" -type "double3" -3 145 0 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "clavicle";
createNode locator -n "clavicle_r_clavicle_guideShape" -p "clavicle_r_clavicle_guide";
	rename -uid "F8041892-4A04-B341-8BC9-33B22BE29212";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "clavicle_r_clavicle_end_guide" -p "clavicle_r_clavicle_guide";
	rename -uid "3ECE9CF6-4AD3-6689-7DE2-61AAD5C16163";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 9;
	setAttr ".t" -type "double3" -12 1 -3 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "clavicle_end";
createNode locator -n "clavicle_r_clavicle_end_guideShape" -p "clavicle_r_clavicle_end_guide";
	rename -uid "30628151-4CAB-6AC1-FF4B-EDA08413CBE7";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 1.5 1.5 1.5 ;
createNode transform -n "clavicle_r_clavicle_end_guide_crv" -p "clavicle_r_guide";
	rename -uid "A22B8DA2-4581-B72F-51E3-A4B3A07EAAD1";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape6" -p "clavicle_r_clavicle_end_guide_crv";
	rename -uid "516C60BC-458E-4C1B-AE0C-66A89C7F8BDC";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		-3 145 0
		0 0 0
		;
createNode transform -n "arm_r_guide" -p "guides_grp";
	rename -uid "7AE82260-49AB-F072-21D1-859B9B1E13E4";
	addAttr -ci true -sn "guideData" -ln "guideData" -dt "string";
	setAttr ".guideData" -type "string" "{\"module\": \"rigging.modules.limb.limb.Limb\", \"kwargs\": {\"name\": \"arm_r\", \"fk_names\": [\"upperarm\", \"lowerarm\", \"wrist\"], \"inputs\": {\"input_fk\": \"clavicle_r_ctrl\", \"polevector\": \"main_space\", \"input_ik\": \"hand_01_r_ik_srt\"}, \"spaces\": {\"clavicle\": \"clavicle_r_ctrl\", \"body\": \"body_ctrl\", \"global\": \"main_space\", \"hand\": \"hand_01_r_ik_srt\"}, \"parent\": \"rig_grp\", \"ikfk\": \"global_ctrl.r_arm\", \"isLeg\": false, \"pv_distance\": 50.0, \"stretch\": true, \"ik_attr_obj\": null}, \"guide_options\": {}}";
createNode transform -n "arm_r_bone01_guide" -p "arm_r_guide";
	rename -uid "C8F7982C-4B99-7367-CCC8-1DB5792D7431";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".t" -type "double3" -17 145 -2 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone01";
createNode locator -n "arm_r_bone01_guideShape" -p "arm_r_bone01_guide";
	rename -uid "5B58793F-4B11-07EB-DACD-C6A3016B7922";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "arm_r_bone02_guide" -p "arm_r_bone01_guide";
	rename -uid "9025C722-4663-6E2E-DE3F-D7A0978F8C72";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".t" -type "double3" -23 -13 -7 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone02";
createNode locator -n "arm_r_bone02_guideShape" -p "arm_r_bone02_guide";
	rename -uid "B454990F-4F98-116F-5E6A-B0823A99B7F9";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "arm_r_bone03_guide" -p "arm_r_bone02_guide";
	rename -uid "43918348-43EC-7E33-05AF-82835DAE290A";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".t" -type "double3" -18 -17 8 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone03";
createNode locator -n "arm_r_bone03_guideShape" -p "arm_r_bone03_guide";
	rename -uid "0A71958B-4ADE-BCD9-2E1F-02BB4B6B0328";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "arm_r_bone02_guide_crv" -p "arm_r_guide";
	rename -uid "AB33E32F-4702-ADD6-652C-DE9920FABF34";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape7" -p "arm_r_bone02_guide_crv";
	rename -uid "5BF62B3A-4E5B-E9AC-84E9-909C474EC517";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		-17 145 -2
		0 0 0
		;
createNode transform -n "arm_r_bone03_guide_crv" -p "arm_r_guide";
	rename -uid "4BB33425-4EA0-CC21-21FF-13B62B579BFF";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape8" -p "arm_r_bone03_guide_crv";
	rename -uid "A5A1C089-4B1E-83DB-19D6-2296F6B03E7E";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		-44 145 -6
		0 0 0
		;
createNode transform -n "leg_r_guide" -p "guides_grp";
	rename -uid "577A88D9-4031-4AF1-5EB1-508856C39AA6";
	addAttr -ci true -sn "guideData" -ln "guideData" -dt "string";
	setAttr ".guideData" -type "string" "{\"module\": \"rigging.modules.limb.limb.Limb\", \"kwargs\": {\"name\": \"leg_r\", \"fk_names\": [\"upperleg\", \"lowerleg\", \"ankle\"], \"inputs\": {\"input_fk\": \"pelvis_ctrl\", \"polevector\": \"main_space\", \"input_ik\": \"foot_r_ik_ctrl\", \"input_footroll\": \"foot_r_ik_ctrl\"}, \"spaces\": {\"body\": \"body_ctrl\", \"global\": \"main_space\", \"foot\": \"foot_r_ik_ctrl\"}, \"parent\": \"rig_grp\", \"ikfk\": \"global_ctrl.r_leg\", \"isLeg\": true, \"pv_distance\": 50.0, \"stretch\": false, \"ik_attr_obj\": null}, \"guide_options\": {}}";
createNode transform -n "leg_r_bone01_guide" -p "leg_r_guide";
	rename -uid "9657F379-4DB6-3DAC-312C-A6B703DB5AEF";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".t" -type "double3" -10 95 0 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone01";
createNode locator -n "leg_r_bone01_guideShape" -p "leg_r_bone01_guide";
	rename -uid "E96A1A63-486D-B388-5CD0-E79E6927268D";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "leg_r_bone02_guide" -p "leg_r_bone01_guide";
	rename -uid "1ED0822C-4BC9-7675-5A2E-21B68E30B3DD";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".t" -type "double3" -1 -43 6 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone02";
createNode locator -n "leg_r_bone02_guideShape" -p "leg_r_bone02_guide";
	rename -uid "5A997F10-4152-9CAD-C6E7-1081FBDF21BA";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "leg_r_bone03_guide" -p "leg_r_bone02_guide";
	rename -uid "832AEAB8-4C47-A9B1-2D5D-6CA50AE2A56B";
	addAttr -ci true -sn "guideKey" -ln "guideKey" -dt "string";
	setAttr ".ove" yes;
	setAttr ".ovc" 13;
	setAttr ".t" -type "double3" -1 -43 -9 ;
	setAttr -l on -k off ".rx";
	setAttr -l on -k off ".ry";
	setAttr -l on -k off ".rz";
	setAttr -l on ".guideKey" -type "string" "bone03";
createNode locator -n "leg_r_bone03_guideShape" -p "leg_r_bone03_guide";
	rename -uid "77BA09CE-40C9-9F3A-F5A6-D587C900C099";
	setAttr -k off ".v";
	setAttr ".los" -type "double3" 3 3 3 ;
createNode transform -n "leg_r_bone02_guide_crv" -p "leg_r_guide";
	rename -uid "85BD997E-4DFC-B85B-71BA-6A824A8ACC25";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape9" -p "leg_r_bone02_guide_crv";
	rename -uid "7E7C9728-4E7A-EC99-0A3E-B099750A08BC";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		-10 95 0
		0 0 0
		;
createNode transform -n "leg_r_bone03_guide_crv" -p "leg_r_guide";
	rename -uid "2CBA2A8F-4470-DA07-576F-33A7565DD5F6";
	setAttr ".ovdt" 1;
	setAttr ".ove" yes;
	setAttr ".it" no;
createNode nurbsCurve -n "curveShape10" -p "leg_r_bone03_guide_crv";
	rename -uid "22FEEA13-4E69-DC3B-6919-BBA8101B5551";
	setAttr -k off ".v";
	setAttr -s 2 ".cp";
	setAttr ".cc" -type "nurbsCurve" 
		1 1 0 no 3
		2 0 1
		2
		-10 52 4
		0 0 0
		;
createNode transform -n "stand_in_drivers";
	rename -uid "74E294C8-41D3-C3B0-ADB2-A3AF5BB6B8B8";
createNode transform -n "body_ctrl" -p "stand_in_drivers";
	rename -uid "3C1F3AA7-4D43-230A-4C71-67B04FA1D6E6";
createNode transform -n "foot_l_ik_ctrl" -p "stand_in_drivers";
	rename -uid "2D516272-4537-3396-472D-CF8F9F48E553";
	addAttr -ci true -sn "matrix_constraint_foot_l_ik_ctrl_to_ankle_l_ik_srt_zero_srt_cnst" 
		-ln "matrix_constraint_foot_l_ik_ctrl_to_ankle_l_ik_srt_zero_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_foot_l_ik_ctrl_to_ankle_l_ik_footroll_srt_zero_srt_cnst" 
		-ln "matrix_constraint_foot_l_ik_ctrl_to_ankle_l_ik_footroll_srt_zero_srt_cnst" -dt "string";
	setAttr ".matrix_constraint_foot_l_ik_ctrl_to_ankle_l_ik_srt_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['foot_l_ik_ctrl', 'ankle_l_ik_srt_zero', False, 'srt', True], 'nodes': ['foot_l_ik_cnst_mm', 'foot_l_ik_cnst_dmm']}";
	setAttr ".matrix_constraint_foot_l_ik_ctrl_to_ankle_l_ik_footroll_srt_zero_srt_cnst" 
		-type "string" "{'type': 'matrix_constraint', 'attributes': ['foot_l_ik_ctrl', 'ankle_l_ik_footroll_srt_zero', False, 'srt', True], 'nodes': ['foot_l_ik_cnst_mm2', 'foot_l_ik_cnst_dmm2']}";
createNode transform -n "foot_r_ik_ctrl" -p "stand_in_drivers";
	rename -uid "E76364F0-4E20-6583-3E49-BB84F32C1C3D";
	addAttr -ci true -sn "matrix_constraint_foot_r_ik_ctrl_to_ankle_r_ik_srt_zero_srt_cnst" 
		-ln "matrix_constraint_foot_r_ik_ctrl_to_ankle_r_ik_srt_zero_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_foot_r_ik_ctrl_to_ankle_r_ik_footroll_srt_zero_srt_cnst" 
		-ln "matrix_constraint_foot_r_ik_ctrl_to_ankle_r_ik_footroll_srt_zero_srt_cnst" -dt "string";
	setAttr ".matrix_constraint_foot_r_ik_ctrl_to_ankle_r_ik_srt_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['foot_r_ik_ctrl', 'ankle_r_ik_srt_zero', False, 'srt', True], 'nodes': ['foot_r_ik_cnst_mm', 'foot_r_ik_cnst_dmm']}";
	setAttr ".matrix_constraint_foot_r_ik_ctrl_to_ankle_r_ik_footroll_srt_zero_srt_cnst" 
		-type "string" "{'type': 'matrix_constraint', 'attributes': ['foot_r_ik_ctrl', 'ankle_r_ik_footroll_srt_zero', False, 'srt', True], 'nodes': ['foot_r_ik_cnst_mm2', 'foot_r_ik_cnst_dmm2']}";
createNode transform -n "hand_01_l_ik_srt" -p "stand_in_drivers";
	rename -uid "A43400A6-48EE-A06D-61E9-73B6481573D1";
	addAttr -ci true -sn "matrix_constraint_hand_01_l_ik_srt_to_wrist_l_ik_srt_zero_srt_cnst" 
		-ln "matrix_constraint_hand_01_l_ik_srt_to_wrist_l_ik_srt_zero_srt_cnst" -dt "string";
	setAttr ".matrix_constraint_hand_01_l_ik_srt_to_wrist_l_ik_srt_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['hand_01_l_ik_srt', 'wrist_l_ik_srt_zero', False, 'srt', True], 'nodes': ['hand_01_l_ik_cnst_mm', 'hand_01_l_ik_cnst_dmm']}";
createNode transform -n "hand_01_r_ik_srt" -p "stand_in_drivers";
	rename -uid "6CECE0A3-4636-3205-A3CC-A4A5832B7508";
	addAttr -ci true -sn "matrix_constraint_hand_01_r_ik_srt_to_wrist_r_ik_srt_zero_srt_cnst" 
		-ln "matrix_constraint_hand_01_r_ik_srt_to_wrist_r_ik_srt_zero_srt_cnst" -dt "string";
	setAttr ".matrix_constraint_hand_01_r_ik_srt_to_wrist_r_ik_srt_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['hand_01_r_ik_srt', 'wrist_r_ik_srt_zero', False, 'srt', True], 'nodes': ['hand_01_r_ik_cnst_mm', 'hand_01_r_ik_cnst_dmm']}";
createNode transform -n "main_space" -p "stand_in_drivers";
	rename -uid "0E89ACCF-4EC6-11EA-8D85-D49E857AA893";
	addAttr -ci true -sn "parentConstraint_main_space_to_leg_r_pv_ik_ctrl_zero__cnst" 
		-ln "parentConstraint_main_space_to_leg_r_pv_ik_ctrl_zero__cnst" -dt "string";
	addAttr -ci true -sn "scaleConstraint_main_space_to_leg_r_pv_ik_ctrl_zero__cnst" 
		-ln "scaleConstraint_main_space_to_leg_r_pv_ik_ctrl_zero__cnst" -dt "string";
	addAttr -ci true -sn "parentConstraint_main_space_to_leg_l_pv_ik_ctrl_zero__cnst" 
		-ln "parentConstraint_main_space_to_leg_l_pv_ik_ctrl_zero__cnst" -dt "string";
	addAttr -ci true -sn "scaleConstraint_main_space_to_leg_l_pv_ik_ctrl_zero__cnst" 
		-ln "scaleConstraint_main_space_to_leg_l_pv_ik_ctrl_zero__cnst" -dt "string";
	addAttr -ci true -sn "parentConstraint_main_space_to_arm_r_pv_ik_ctrl_zero__cnst" 
		-ln "parentConstraint_main_space_to_arm_r_pv_ik_ctrl_zero__cnst" -dt "string";
	addAttr -ci true -sn "scaleConstraint_main_space_to_arm_r_pv_ik_ctrl_zero__cnst" 
		-ln "scaleConstraint_main_space_to_arm_r_pv_ik_ctrl_zero__cnst" -dt "string";
	addAttr -ci true -sn "parentConstraint_main_space_to_arm_l_pv_ik_ctrl_zero__cnst" 
		-ln "parentConstraint_main_space_to_arm_l_pv_ik_ctrl_zero__cnst" -dt "string";
	addAttr -ci true -sn "scaleConstraint_main_space_to_arm_l_pv_ik_ctrl_zero__cnst" 
		-ln "scaleConstraint_main_space_to_arm_l_pv_ik_ctrl_zero__cnst" -dt "string";
	setAttr ".parentConstraint_main_space_to_leg_r_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'leg_r_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'parentConstraint', True], 'nodes': ['leg_r_pv_ik_ctrl_zero_cns']}";
	setAttr ".scaleConstraint_main_space_to_leg_r_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'leg_r_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'scaleConstraint', True], 'nodes': ['leg_r_pv_ik_ctrl_zero_scns']}";
	setAttr ".parentConstraint_main_space_to_leg_l_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'leg_l_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'parentConstraint', True], 'nodes': ['leg_l_pv_ik_ctrl_zero_cns']}";
	setAttr ".scaleConstraint_main_space_to_leg_l_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'leg_l_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'scaleConstraint', True], 'nodes': ['leg_l_pv_ik_ctrl_zero_scns']}";
	setAttr ".parentConstraint_main_space_to_arm_r_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'arm_r_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'parentConstraint', True], 'nodes': ['arm_r_pv_ik_ctrl_zero_cns']}";
	setAttr ".scaleConstraint_main_space_to_arm_r_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'arm_r_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'scaleConstraint', True], 'nodes': ['arm_r_pv_ik_ctrl_zero_scns']}";
	setAttr ".parentConstraint_main_space_to_arm_l_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'arm_l_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'parentConstraint', True], 'nodes': ['arm_l_pv_ik_ctrl_zero_cns']}";
	setAttr ".scaleConstraint_main_space_to_arm_l_pv_ik_ctrl_zero__cnst" -type "string" "{'type': 'constraint', 'attributes': ['main_space', 'arm_l_pv_ik_ctrl_zero', False, '', '', '', [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, '', [0.0, 1.0, 0.0], 'scaleConstraint', True], 'nodes': ['arm_l_pv_ik_ctrl_zero_scns']}";
createNode transform -n "pelvis_ctrl" -p "stand_in_drivers";
	rename -uid "80EE3FD3-4F0F-E182-8117-0186F485A379";
	addAttr -ci true -sn "matrix_constraint_pelvis_ctrl_to_upperleg_r_fk_ctrl_zero_srt_cnst" 
		-ln "matrix_constraint_pelvis_ctrl_to_upperleg_r_fk_ctrl_zero_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_pelvis_ctrl_to_leg_01_r_ik_jnt_srt_cnst" 
		-ln "matrix_constraint_pelvis_ctrl_to_leg_01_r_ik_jnt_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_pelvis_ctrl_to_leg_01_r_ik_footroll_jnt_srt_cnst" 
		-ln "matrix_constraint_pelvis_ctrl_to_leg_01_r_ik_footroll_jnt_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_pelvis_ctrl_to_upperleg_l_fk_ctrl_zero_srt_cnst" 
		-ln "matrix_constraint_pelvis_ctrl_to_upperleg_l_fk_ctrl_zero_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_pelvis_ctrl_to_leg_01_l_ik_jnt_srt_cnst" 
		-ln "matrix_constraint_pelvis_ctrl_to_leg_01_l_ik_jnt_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_pelvis_ctrl_to_leg_01_l_ik_footroll_jnt_srt_cnst" 
		-ln "matrix_constraint_pelvis_ctrl_to_leg_01_l_ik_footroll_jnt_srt_cnst" -dt "string";
	setAttr ".matrix_constraint_pelvis_ctrl_to_upperleg_r_fk_ctrl_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['pelvis_ctrl', 'upperleg_r_fk_ctrl_zero', False, 'srt', True], 'nodes': ['pelvis_cnst_mm', 'pelvis_cnst_dmm']}";
	setAttr ".matrix_constraint_pelvis_ctrl_to_leg_01_r_ik_jnt_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['pelvis_ctrl', 'leg_01_r_ik_jnt', False, 'srt', True], 'nodes': ['pelvis_cnst_mm1', 'pelvis_cnst_dmm1', 'pelvis_jo_cnst_mm', 'pelvis_jo_cnst_dmm']}";
	setAttr ".matrix_constraint_pelvis_ctrl_to_leg_01_r_ik_footroll_jnt_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['pelvis_ctrl', 'leg_01_r_ik_footroll_jnt', False, 'srt', True], 'nodes': ['pelvis_cnst_mm2', 'pelvis_cnst_dmm2', 'pelvis_jo_cnst_mm1', 'pelvis_jo_cnst_dmm1']}";
	setAttr ".matrix_constraint_pelvis_ctrl_to_upperleg_l_fk_ctrl_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['pelvis_ctrl', 'upperleg_l_fk_ctrl_zero', False, 'srt', True], 'nodes': ['pelvis_cnst_mm3', 'pelvis_cnst_dmm3']}";
	setAttr ".matrix_constraint_pelvis_ctrl_to_leg_01_l_ik_jnt_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['pelvis_ctrl', 'leg_01_l_ik_jnt', False, 'srt', True], 'nodes': ['pelvis_cnst_mm4', 'pelvis_cnst_dmm4', 'pelvis_jo_cnst_mm2', 'pelvis_jo_cnst_dmm2']}";
	setAttr ".matrix_constraint_pelvis_ctrl_to_leg_01_l_ik_footroll_jnt_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['pelvis_ctrl', 'leg_01_l_ik_footroll_jnt', False, 'srt', True], 'nodes': ['pelvis_cnst_mm5', 'pelvis_cnst_dmm5', 'pelvis_jo_cnst_mm3', 'pelvis_jo_cnst_dmm3']}";
createNode transform -n "spine_03_ctrl" -p "stand_in_drivers";
	rename -uid "C8765DE4-40F2-D7F3-A007-EC8E8C063AC9";
	addAttr -ci true -sn "matrix_constraint_spine_03_ctrl_to_clavicle_r_ctrl_zero_srt_cnst" 
		-ln "matrix_constraint_spine_03_ctrl_to_clavicle_r_ctrl_zero_srt_cnst" -dt "string";
	addAttr -ci true -sn "matrix_constraint_spine_03_ctrl_to_clavicle_l_ctrl_zero_srt_cnst" 
		-ln "matrix_constraint_spine_03_ctrl_to_clavicle_l_ctrl_zero_srt_cnst" -dt "string";
	setAttr ".matrix_constraint_spine_03_ctrl_to_clavicle_r_ctrl_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['spine_03_ctrl', 'clavicle_r_ctrl_zero', False, 'srt', True], 'nodes': ['spine_03_cnst_mm', 'spine_03_cnst_dmm']}";
	setAttr ".matrix_constraint_spine_03_ctrl_to_clavicle_l_ctrl_zero_srt_cnst" -type "string" "{'type': 'matrix_constraint', 'attributes': ['spine_03_ctrl', 'clavicle_l_ctrl_zero', False, 'srt', True], 'nodes': ['spine_03_cnst_mm1', 'spine_03_cnst_dmm1']}";
createNode transform -n "README_limb_guides";
	rename -uid "0C5A47B7-466B-B3EF-3CFF-FEB1DA2FC851";
	addAttr -ci true -sn "notes" -ln "notes" -dt "string";
	setAttr ".notes" -type "string" "Limb guide example (rigging.guides.guide)\n\nguides_grp: guide locators per module (blue left, red right, pink = helper aim guides).\n  Move the locators, orientation is computed: bones aim +x at the next guide, +y toward the bend.\nrig_grp: modules built from those guides with guide.build_modules().\n\nRebuild after moving guides:\n  import maya.cmds as cmds\n  from rigging.guides import guide\n  from rigging.utils.rig import replace_temporary_inputs\n  cmds.delete(cmds.listRelatives('rig_grp', children=True))\n  guide.build_modules()\n  replace_temporary_inputs()\n\nMirror: guide.mirror_guide('arm_l_guide') (delete arm_r_guide first)\nSave/load: guide.export_guides(path) / guide.import_guides(path)\n";
createNode lightLinker -s -n "lightLinker1";
	rename -uid "CE25B214-4C09-F624-5280-9686CC0D30AB";
	setAttr -s 2 ".lnk";
	setAttr -s 2 ".slnk";
createNode displayLayerManager -n "layerManager";
	rename -uid "77B44729-4052-B23A-64D8-4F824CBC2D8E";
createNode displayLayer -n "defaultLayer";
	rename -uid "ECA6FE72-42D9-FBB0-F77A-CCB7155B0A2E";
	setAttr ".ufem" -type "stringArray" 0  ;
createNode renderLayerManager -n "renderLayerManager";
	rename -uid "728BCFE9-4D17-5DE5-A8B2-109353D1FD24";
createNode renderLayer -n "defaultRenderLayer";
	rename -uid "3D66CCF2-45F1-D765-75AA-9182E0893004";
	setAttr ".g" yes;
createNode reverse -n "l_arm_rev";
	rename -uid "E096FC0E-4C82-68B8-1170-3B87AB18A81A";
createNode reverse -n "r_arm_rev";
	rename -uid "93BA60E0-45DB-B85C-686F-DABD7F94B55F";
createNode reverse -n "l_leg_rev";
	rename -uid "E257556D-4706-1CD5-69A4-E7A23F76D1BC";
createNode reverse -n "r_leg_rev";
	rename -uid "5E1C9D02-4895-43B0-640C-11A607CB4A78";
createNode blendMatrix -n "upperleg_r_fk_ctrl_space_translate_blm";
	rename -uid "550F0097-46B2-715E-A4C6-B08499BC3535";
	setAttr -s 2 ".tgt";
createNode blendMatrix -n "upperleg_r_fk_ctrl_space_rotate_blm";
	rename -uid "A7C531AC-4201-218D-8100-73AE11867D9C";
	setAttr -s 2 ".tgt";
createNode decomposeMatrix -n "upperleg_r_fk_ctrl_space_translate_dmm";
	rename -uid "A59E0516-4431-8A14-0E76-679A1818EA41";
createNode decomposeMatrix -n "upperleg_r_fk_ctrl_space_rotate_dmm";
	rename -uid "E552354E-41BC-5C0F-7387-5B8B212732AC";
createNode multMatrix -n "body_cnst_mm";
	rename -uid "AC3F452B-449D-AEE4-5FF0-8CBB1BDCCECB";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925318 0.9901422929757836 -0.13815938971755104 0
		 -0.0032121405649900296 -0.13812204429459071 -0.99041000753873309 0 -0.99972969319684601 0.023249527748763828 -4.4408920985006271e-16 0
		 -10 95 -1.7593215907018824e-15 1;
createNode decomposeMatrix -n "body_cnst_dmm";
	rename -uid "10694506-4930-6E4F-9B1E-D9A9031CBFE8";
createNode multMatrix -n "main_cnst_mm";
	rename -uid "81333FAF-48DF-C631-D89B-9D84221A3CD8";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925318 0.9901422929757836 -0.13815938971755104 0
		 -0.0032121405649900296 -0.13812204429459071 -0.99041000753873309 0 -0.99972969319684601 0.023249527748763828 -4.4408920985006271e-16 0
		 -10 95 -1.7593215907018824e-15 1;
createNode decomposeMatrix -n "main_cnst_dmm";
	rename -uid "F3602348-4B5A-22D4-53B4-69B708CB0F4D";
createNode multMatrix -n "pelvis_cnst_mm";
	rename -uid "77D292BC-47AC-8017-D6F1-C787C99F6075";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925318 0.9901422929757836 -0.13815938971755104 0
		 -0.0032121405649900301 -0.13812204429459074 -0.99041000753873321 0 -0.99972969319684579 0.023249527748763824 -4.4408920985006262e-16 0
		 -10 95 0 1;
createNode decomposeMatrix -n "pelvis_cnst_dmm";
	rename -uid "DF5CFEA7-4D49-D39A-373E-759212FE6C23";
createNode objectSet -n "leg_r_fk_controls";
	rename -uid "9E92D0A2-4745-B880-5D5C-E68AF393ED1F";
	setAttr ".ihi" 1;
	setAttr -s 2 ".dsm";
createNode multMatrix -n "foot_r_ik_cnst_mm";
	rename -uid "1285F447-41EF-781F-4991-D08D1D4AF0D5";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.022756677931351499 0.97853715104811256 0.20481010138216305 0
		 0.0047617381353122204 0.20475473981840486 -0.9788017278140797 0 -0.99972969319684579 0.023249527748763817 -4.4408920985006262e-16 0
		 -12 9 -3 1;
createNode decomposeMatrix -n "foot_r_ik_cnst_dmm";
	rename -uid "760D5221-4719-2B10-F3BA-AFB96C161B3A";
createNode blendMatrix -n "leg_r_pv_ik_ctrl_space_blm";
	rename -uid "C312CDE3-49C9-F8ED-F933-EBBED4886998";
	setAttr -s 3 ".tgt";
createNode decomposeMatrix -n "leg_r_pv_ik_ctrl_space_dmm";
	rename -uid "63467157-4F74-0885-3085-298F7B21DBEF";
createNode multMatrix -n "body_cnst_mm1";
	rename -uid "7BBF7DFF-4162-B629-358C-2A8D51273142";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" -1 1.2246467991473532e-16 0 0 0 0 1 0 1.2246467991473532e-16 1 0 0
		 -11.040515909973921 50.257815871121231 55.969622301175356 1;
createNode decomposeMatrix -n "body_cnst_dmm1";
	rename -uid "3E0C58AE-43EE-9479-90EA-FBA92D81E53C";
createNode multMatrix -n "main_cnst_mm1";
	rename -uid "509CBCE7-4FFA-9BEC-3D4E-88A639BC62EC";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" -1 1.2246467991473532e-16 0 0 0 0 1 0 1.2246467991473532e-16 1 0 0
		 -11.040515909973921 50.257815871121231 55.969622301175356 1;
createNode decomposeMatrix -n "main_cnst_dmm1";
	rename -uid "77FD44F5-40E8-B73E-FEDA-2A85AE15E043";
createNode multMatrix -n "foot_r_ik_cnst_mm1";
	rename -uid "5A11D994-46F8-615D-9359-FA972C7E00DE";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" -1 1.2246467991473532e-16 0 0 0 0 1 0 1.2246467991473532e-16 1 0 0
		 -11.040515909973921 50.257815871121231 55.969622301175356 1;
createNode decomposeMatrix -n "foot_r_ik_cnst_dmm1";
	rename -uid "AEEF0868-4F3A-1795-15D3-72A516203AD9";
createNode ikRPsolver -n "ikRPsolver";
	rename -uid "2C6D06AB-43DF-6CEA-6FDA-7DADF406DF0C";
createNode multMatrix -n "pelvis_cnst_mm1";
	rename -uid "9610AB82-4C8D-8C3F-1C56-EBB06432B016";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925321 0.99014229297578371 -0.13815938971755107 0
		 -0.0032121405649900301 -0.13812204429459074 -0.99041000753873321 0 -0.99972969319684579 0.023249527748763824 -4.4408920985006262e-16 0
		 -10 95 0 1;
createNode decomposeMatrix -n "pelvis_cnst_dmm1";
	rename -uid "E2138895-467E-B52B-F34F-539E90ED096C";
createNode multMatrix -n "pelvis_jo_cnst_mm";
	rename -uid "649FB9DA-4F80-8F82-4F2E-B699A8B7F61F";
	setAttr -s 2 ".i";
	setAttr ".i[1]" -type "matrix" 0.023026564952924791 -0.003212140564989978 -0.9997296931968459 0
		 0.9901422929757836 -0.1381220442945908 0.023249527748763467 0 -0.13815938971755104 -0.99041000753873343 -4.582998382028586e-16 0
		 0 0 0 1;
createNode decomposeMatrix -n "pelvis_jo_cnst_dmm";
	rename -uid "8FB1EA02-4690-AC91-0113-E880FF737381";
createNode multMatrix -n "foot_r_ik_cnst_mm2";
	rename -uid "76FCF4D3-421E-0949-3A44-008C5A35D73F";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.022756677931351499 0.97853715104811256 0.20481010138216305 0
		 0.0047617381353122204 0.20475473981840486 -0.9788017278140797 0 -0.99972969319684579 0.023249527748763817 -4.4408920985006262e-16 0
		 -12 9 -3 1;
createNode decomposeMatrix -n "foot_r_ik_cnst_dmm2";
	rename -uid "500318FE-461A-DD6F-762A-528728859566";
createNode multMatrix -n "pelvis_cnst_mm2";
	rename -uid "F07A627B-454F-E49B-7C59-919EBD812E74";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925321 0.99014229297578371 -0.13815938971755107 0
		 -0.0032121405649900301 -0.13812204429459074 -0.99041000753873321 0 -0.99972969319684579 0.023249527748763824 -4.4408920985006262e-16 0
		 -10 95 0 1;
createNode decomposeMatrix -n "pelvis_cnst_dmm2";
	rename -uid "553CF64E-4C83-584F-B650-4683665EAD5C";
createNode multMatrix -n "pelvis_jo_cnst_mm1";
	rename -uid "A48DCA3E-4BD1-B52A-5022-5DBEFE3438E2";
	setAttr -s 2 ".i";
	setAttr ".i[1]" -type "matrix" 0.023026564952924791 -0.003212140564989978 -0.9997296931968459 0
		 0.9901422929757836 -0.1381220442945908 0.023249527748763467 0 -0.13815938971755104 -0.99041000753873343 -4.582998382028586e-16 0
		 0 0 0 1;
createNode decomposeMatrix -n "pelvis_jo_cnst_dmm1";
	rename -uid "A9036801-4585-56F8-1E4B-8DAC273E4CB3";
createNode blendMatrix -n "leg_01_r_ikfk_ikfk_tmp_blm";
	rename -uid "E2637ED2-4C84-4D4C-BB99-E685B5E71105";
createNode decomposeMatrix -n "leg_01_r_ikfk_dmm";
	rename -uid "D1487343-4663-B097-B01E-369B745BF7E4";
createNode blendMatrix -n "leg_02_r_ikfk_ikfk_tmp_blm";
	rename -uid "6A86ACAD-4014-3109-CF58-75815A2F3679";
createNode decomposeMatrix -n "leg_02_r_ikfk_dmm";
	rename -uid "9A2ABFF2-4EB2-B794-DA39-B2AD75F43B17";
createNode blendMatrix -n "leg_03_r_ikfk_ikfk_tmp_blm";
	rename -uid "280B585C-40CF-B030-79E9-5B927C7B4BCD";
createNode decomposeMatrix -n "leg_03_r_ikfk_dmm";
	rename -uid "EC8CC49D-4408-9ECD-2624-D4BA186300E7";
createNode multMatrix -n "leg_01_r_ik_cnst_mm";
	rename -uid "BD754012-4226-C586-099E-02BBC2830D00";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 -2.7755575615628914e-17 1.2189409974965871e-17 0
		 -2.7755575615628914e-17 1.0000000000000002 -5.5531617432823013e-19 0 -4.1395913820461104e-16 5.8624913829567476e-17 0.99999999999999989 0
		 0 0 -1.7763568394002505e-15 1;
createNode decomposeMatrix -n "leg_01_r_ik_cnst_dmm";
	rename -uid "5DF04C56-4C42-505F-9B02-62AC6CBABA1A";
createNode multMatrix -n "upperleg_r_fk_cnst_mm";
	rename -uid "D3E27FED-4E24-77D7-33EB-4A99EF79EB8F";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000002 -5.5511151231257827e-17 4.0424322264134112e-17 0
		 0 1.0000000000000002 -1.0222690134364021e-18 0 -4.1742858515656465e-16 5.8191232960573225e-17 0.99999999999999989 0
		 0 0 0 1;
createNode decomposeMatrix -n "upperleg_r_fk_cnst_dmm";
	rename -uid "A42024C1-4115-5AC0-6984-73976E9F8BD1";
createNode multMatrix -n "leg_02_r_ik_cnst_mm";
	rename -uid "3EB4F799-4805-13AA-12DD-159AE157F15C";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 -1.9428902930940239e-16 -2.7876775132875914e-17 0
		 -1.1102230246251565e-16 1.0000000000000004 4.4068318686760622e-17 0 2.4558239824738457e-16 5.130139771395664e-17 1.0000000000000002 0
		 0 8.8817841970012523e-16 -3.5527136788005009e-15 1;
createNode decomposeMatrix -n "leg_02_r_ik_cnst_dmm";
	rename -uid "5B337045-4EDE-2959-271C-18A86BD26A97";
createNode multMatrix -n "lowerleg_r_fk_cnst_mm";
	rename -uid "37675721-4C71-F241-67E0-20AA0119E00C";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.99999999999999989 -2.7755575615628914e-17 6.8176943866602283e-18 0
		 -1.1102230246251565e-16 1 5.100721259066785e-17 0 -4.4830699214333827e-16 -1.2130358814573581e-16 0.99999999999999989 0
		 -7.1054273576010019e-15 -8.8817841970012523e-16 0 1;
createNode decomposeMatrix -n "lowerleg_r_fk_cnst_dmm";
	rename -uid "DD0A3994-4450-3CE4-FBAF-75B34B4F5854";
createNode multMatrix -n "leg_03_r_ik_cnst_mm";
	rename -uid "965C6CAE-41A8-9BFC-4B82-418987C8D46E";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.99999999999999989 -2.2204460492503131e-16 -2.5852129844037382e-17 0
		 -8.3266726846886741e-17 1.0000000000000009 5.097312638258311e-17 0 1.6578511835245145e-16 1.8341651670397305e-17 1.0000000000000004 0
		 1.3322676295501878e-14 1.0658141036401503e-14 7.1054273576010019e-15 1;
createNode decomposeMatrix -n "leg_03_r_ik_cnst_dmm";
	rename -uid "76D56723-4170-80F5-B1E5-72B563A68CE9";
createNode multMatrix -n "ankle_r_fk_cnst_mm";
	rename -uid "E5511333-4ED5-4F4D-6138-2FBFD1A642BF";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.99999999999999989 -8.3266726846886741e-17 -1.8515292755381762e-17 0
		 -1.1102230246251565e-16 1 5.2540775160643063e-17 0 5.1293368937982178e-17 -3.8036861298849271e-17 0.99999999999999989 0
		 -8.8817841970012523e-16 6.2172489379008766e-15 1.7763568394002505e-15 1;
createNode decomposeMatrix -n "ankle_r_fk_cnst_dmm";
	rename -uid "5AE86682-41EC-CD44-5E95-BE80D5BC0255";
createNode objectSet -n "leg_r_module_controls";
	rename -uid "DED78D23-4F22-5CE2-DFA1-B8B4F3D1E523";
	setAttr ".ihi" 1;
	setAttr -s 3 ".dsm";
createNode blendMatrix -n "upperleg_l_fk_ctrl_space_translate_blm";
	rename -uid "C226E6D8-41BB-4EE3-75DD-008FEC22FD74";
	setAttr -s 2 ".tgt";
createNode blendMatrix -n "upperleg_l_fk_ctrl_space_rotate_blm";
	rename -uid "BA377EF8-48D4-67D3-6AC4-839922D40CBA";
	setAttr -s 2 ".tgt";
createNode decomposeMatrix -n "upperleg_l_fk_ctrl_space_translate_dmm";
	rename -uid "9945E5D0-45FB-414F-1482-4ABAE183436C";
createNode decomposeMatrix -n "upperleg_l_fk_ctrl_space_rotate_dmm";
	rename -uid "6650BBF2-4CE7-5CB0-BC46-109EB8EBFA8D";
createNode multMatrix -n "body_cnst_mm2";
	rename -uid "87060C82-4570-BA40-3521-EAB2375B7FE3";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925318 -0.9901422929757836 0.13815938971755096 0
		 -0.0032121405649903063 0.13812204429459071 0.99041000753873332 0 -0.99972969319684601 -0.023249527748763935 2.2204460492503136e-16 0
		 10.000000000000002 95 -1.7593215907018831e-15 1;
createNode decomposeMatrix -n "body_cnst_dmm2";
	rename -uid "8015D8BA-4E21-94E2-CACF-1E865D061D5F";
createNode multMatrix -n "main_cnst_mm2";
	rename -uid "869B3999-42B0-D042-6D8A-34976070625E";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925318 -0.9901422929757836 0.13815938971755096 0
		 -0.0032121405649903063 0.13812204429459071 0.99041000753873332 0 -0.99972969319684601 -0.023249527748763935 2.2204460492503136e-16 0
		 10.000000000000002 95 -1.7593215907018831e-15 1;
createNode decomposeMatrix -n "main_cnst_dmm2";
	rename -uid "E3F271B4-4D2A-AB12-F6C9-C48CA0C98F70";
createNode multMatrix -n "pelvis_cnst_mm3";
	rename -uid "7CAAA562-4CFC-560D-68FC-E6ACF0A17967";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925318 -0.9901422929757836 0.13815938971755096 0
		 -0.0032121405649903068 0.13812204429459074 0.99041000753873343 0 -0.99972969319684579 -0.023249527748763932 2.2204460492503131e-16 0
		 10 95 0 1;
createNode decomposeMatrix -n "pelvis_cnst_dmm3";
	rename -uid "4A8624E0-4650-997A-31A7-A0BB7C7F163D";
createNode objectSet -n "leg_l_fk_controls";
	rename -uid "0883128A-41D5-AC38-82EE-5DB982B280E2";
	setAttr ".ihi" 1;
	setAttr -s 2 ".dsm";
createNode multMatrix -n "foot_l_ik_cnst_mm";
	rename -uid "F9B497A2-4D8E-44A8-39A3-D7987CF7D3D6";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.022756677931351943 -0.97853715104811245 -0.20481010138216302 0
		 0.004761738135312053 -0.20475473981840464 0.9788017278140797 0 -0.99972969319684579 -0.023249527748764254 2.2204460492503131e-16 0
		 12 9 -3 1;
createNode decomposeMatrix -n "foot_l_ik_cnst_dmm";
	rename -uid "80E6A580-4E3D-9AB6-038B-CFBB41845159";
createNode blendMatrix -n "leg_l_pv_ik_ctrl_space_blm";
	rename -uid "4F0E7031-47AD-86CD-C22B-AA9CA9D86F3C";
	setAttr -s 3 ".tgt";
createNode decomposeMatrix -n "leg_l_pv_ik_ctrl_space_dmm";
	rename -uid "4E19513D-40C0-060B-D3F2-10900F60DE9A";
createNode multMatrix -n "body_cnst_mm3";
	rename -uid "97EF4BBF-423E-5B64-BF21-76AE0B72EE72";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 0 0 0 0 0 -1 0 0 1 0 0 11.040515909973921 50.257815871121231 55.969622301175356 1;
createNode decomposeMatrix -n "body_cnst_dmm3";
	rename -uid "0C590265-41AA-0640-2013-F5A6B507DD8F";
createNode multMatrix -n "main_cnst_mm3";
	rename -uid "2A8252F7-4E0E-8F5C-7449-70B608A1E31C";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 0 0 0 0 0 -1 0 0 1 0 0 11.040515909973921 50.257815871121231 55.969622301175356 1;
createNode decomposeMatrix -n "main_cnst_dmm3";
	rename -uid "19354778-464E-509B-006D-19A64669C3E8";
createNode multMatrix -n "foot_l_ik_cnst_mm1";
	rename -uid "904A73F6-442E-3B15-25AA-69BCB5930807";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 0 0 0 0 0 -1 0 0 1 0 0 11.040515909973921 50.257815871121231 55.969622301175356 1;
createNode decomposeMatrix -n "foot_l_ik_cnst_dmm1";
	rename -uid "A018CBF3-440C-96E8-CED6-4DA4ED895B40";
createNode multMatrix -n "pelvis_cnst_mm4";
	rename -uid "4805DAD3-4DF6-9170-40F1-2085619E31A5";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925432 -0.99014229297578371 0.13815938971755093 0
		 -0.0032121405649900847 0.13812204429459052 0.99041000753873343 0 -0.9997296931968459 -0.023249527748764098 4.4408920985006262e-16 0
		 10 95 0 1;
createNode decomposeMatrix -n "pelvis_cnst_dmm4";
	rename -uid "432596A8-4EF3-024C-BD71-84880F9B784D";
createNode multMatrix -n "pelvis_jo_cnst_mm2";
	rename -uid "AE02FF2A-4C79-0EB3-045D-9DB9B0D5E6BD";
	setAttr -s 2 ".i";
	setAttr ".i[1]" -type "matrix" 0.023026564952925283 -0.0032121405649900439 -0.99972969319684568 0
		 -0.9901422929757836 0.13812204429459068 -0.0232495277487638 0 0.13815938971755079 0.99041000753873343 4.4412561640277019e-16 0
		 0 0 0 1;
createNode decomposeMatrix -n "pelvis_jo_cnst_dmm2";
	rename -uid "09E7A47C-4DD2-7B91-5961-8B9AD3689A1B";
createNode multMatrix -n "foot_l_ik_cnst_mm2";
	rename -uid "01A9BD61-4011-6491-D0F0-B5B39EBEC526";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.022756677931351943 -0.97853715104811245 -0.20481010138216302 0
		 0.004761738135312053 -0.20475473981840464 0.9788017278140797 0 -0.99972969319684579 -0.023249527748764254 2.2204460492503131e-16 0
		 12 9 -3 1;
createNode decomposeMatrix -n "foot_l_ik_cnst_dmm2";
	rename -uid "B79866B4-46CA-1848-82C8-CFA66292F772";
createNode multMatrix -n "pelvis_cnst_mm5";
	rename -uid "DE35EC9E-4ECE-8277-3A16-F08D96FEB603";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.023026564952925432 -0.99014229297578371 0.13815938971755093 0
		 -0.0032121405649900847 0.13812204429459052 0.99041000753873343 0 -0.9997296931968459 -0.023249527748764098 4.4408920985006262e-16 0
		 10 95 0 1;
createNode decomposeMatrix -n "pelvis_cnst_dmm5";
	rename -uid "B3D800B8-4006-4BB7-DF62-72BD5EC540E2";
createNode multMatrix -n "pelvis_jo_cnst_mm3";
	rename -uid "215E8778-45B7-9C89-D334-8E8EE1307A6B";
	setAttr -s 2 ".i";
	setAttr ".i[1]" -type "matrix" 0.023026564952925283 -0.0032121405649900439 -0.99972969319684568 0
		 -0.9901422929757836 0.13812204429459068 -0.0232495277487638 0 0.13815938971755079 0.99041000753873343 4.4412561640277019e-16 0
		 0 0 0 1;
createNode decomposeMatrix -n "pelvis_jo_cnst_dmm3";
	rename -uid "B90D1C1D-4869-196A-1AC9-FDB79AAA73A5";
createNode blendMatrix -n "leg_01_l_ikfk_ikfk_tmp_blm";
	rename -uid "0316D8BF-4B97-7E72-F2D7-0DB05573E0BD";
createNode decomposeMatrix -n "leg_01_l_ikfk_dmm";
	rename -uid "9C24B59D-425A-BDD2-BAAD-62A30DF2C1D1";
createNode blendMatrix -n "leg_02_l_ikfk_ikfk_tmp_blm";
	rename -uid "0FB1408C-46FD-6C0A-0603-55BA238F7944";
createNode decomposeMatrix -n "leg_02_l_ikfk_dmm";
	rename -uid "C7CE264D-478F-48D5-F311-FDACBCF1A228";
createNode blendMatrix -n "leg_03_l_ikfk_ikfk_tmp_blm";
	rename -uid "17981E4E-4DAB-4378-FCA6-6DA866856018";
createNode decomposeMatrix -n "leg_03_l_ikfk_dmm";
	rename -uid "A9CBE2A1-4922-517B-24CE-D29C4E1BE4AA";
createNode multMatrix -n "leg_01_l_ik_cnst_mm";
	rename -uid "4CD498E2-4B5E-B6F4-9BF9-B38A1E12D03D";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 2.7755575615628914e-17 1.2738867653733105e-16 0
		 -2.2204460492503131e-16 1 2.1411556872028955e-16 0 -3.4055327675251971e-16 -1.769027962919593e-16 0.99999999999999989 0
		 0 0 -1.7763568394002505e-15 1;
createNode decomposeMatrix -n "leg_01_l_ik_cnst_dmm";
	rename -uid "590A089E-4492-0A26-1A30-BDA151441987";
createNode multMatrix -n "upperleg_l_fk_cnst_mm";
	rename -uid "BA0A4C20-4F89-84E2-94F2-EDBE1C6C755F";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 5.5511151231257827e-17 2.5797007793531794e-18 0
		 -2.4980018054066022e-16 1 1.0559209978886051e-16 0 9.8824490584571447e-16 -1.3743783721348694e-16 0.99999999999999989 0
		 0 0 -1.7763568394002505e-15 1;
createNode decomposeMatrix -n "upperleg_l_fk_cnst_dmm";
	rename -uid "FF1254F7-4560-8BFD-904A-C5BF611027C0";
createNode multMatrix -n "leg_02_l_ik_cnst_mm";
	rename -uid "4D9B0A89-48D0-E32A-44A1-4A8ADA604378";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000002 2.7755575615628914e-17 1.1044085103698294e-16 0
		 2.7755575615628914e-17 0.99999999999999989 1.422424812729716e-16 0 3.7085665618837565e-16 -3.3329899326233195e-17 1.0000000000000004 0
		 0 -5.3290705182007514e-15 1.7763568394002505e-15 1;
createNode decomposeMatrix -n "leg_02_l_ik_cnst_dmm";
	rename -uid "0848D4B8-453E-B655-8204-8B87EDF740A8";
createNode multMatrix -n "lowerleg_l_fk_cnst_mm";
	rename -uid "A1A93344-4DA1-D13F-B578-A685F2CD4536";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000002 0 -5.1328484217604601e-17 0 5.5511151231257827e-17 0.99999999999999978 -9.4501692302231337e-17 0
		 -4.6218477995115282e-16 2.1696748966974157e-16 1 0 0 -1.0658141036401503e-14 -7.1054273576010019e-15 1;
createNode decomposeMatrix -n "lowerleg_l_fk_cnst_dmm";
	rename -uid "780EEBC2-4AEF-5225-92AF-D6A3186B9A3B";
createNode multMatrix -n "leg_03_l_ik_cnst_mm";
	rename -uid "BAE96DCE-4115-D1BA-276A-6C85864B479A";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.99999999999999989 5.5511151231257827e-17 7.0036737204015415e-17 0
		 0 1 1.4600964646117697e-16 0 -1.7721402430429126e-17 -2.2761892863563561e-16 1.0000000000000004 0
		 8.8817841970012523e-16 -7.9936057773011271e-15 -1.7763568394002505e-15 1;
createNode decomposeMatrix -n "leg_03_l_ik_cnst_dmm";
	rename -uid "B132D23C-4DF5-5113-C47D-65B9DFF7308E";
createNode multMatrix -n "ankle_l_fk_cnst_mm";
	rename -uid "FE0DBDF2-4DC2-8AFE-8B90-9A8B67909256";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 5.5511151231257827e-17 -8.4375549560679038e-17 0
		 0 0.99999999999999989 -9.0998193505024698e-17 0 -1.2217897865969858e-16 2.5513140614123123e-16 1.0000000000000004 0
		 3.730349362740526e-14 0 -1.0658141036401503e-14 1;
createNode decomposeMatrix -n "ankle_l_fk_cnst_dmm";
	rename -uid "D0C98326-4781-4A25-7F1D-7BAA3E1D1222";
createNode objectSet -n "leg_l_module_controls";
	rename -uid "CE220B07-492E-8620-A9E6-6EA084A282AE";
	setAttr ".ihi" 1;
	setAttr -s 3 ".dsm";
createNode multMatrix -n "spine_03_cnst_mm";
	rename -uid "CF113F2E-4785-541E-5B65-5A87DF6FD692";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.96698755683045623 -0.080582296402538015 0.241746889207614 0
		 -0.078176310499410429 -0.9967479588674828 -0.019544077624852656 0 0.24253562503633294 5.2041704279304213e-17 -0.97014250014533188 0
		 -3 145 0 1;
createNode decomposeMatrix -n "spine_03_cnst_dmm";
	rename -uid "399524CF-4B79-03AE-A04F-C7A0EB9BAC97";
createNode objectSet -n "clavicle_r_module_controls";
	rename -uid "05C5F46B-4B1D-5FE7-E70F-899973508DD3";
	setAttr ".ihi" 1;
createNode multMatrix -n "spine_03_cnst_mm1";
	rename -uid "E3A1D8BF-490B-2FE1-19D3-E483C8929915";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.96698755683045623 0.080582296402538042 -0.24174688920761406 0
		 -0.078176310499410456 0.99674795886748291 0.019544077624852611 0 0.242535625036333 0 0.97014250014533188 0
		 3 145 0 1;
createNode decomposeMatrix -n "spine_03_cnst_dmm1";
	rename -uid "9BBA1525-4624-5749-FE39-CF8F756A06E0";
createNode objectSet -n "clavicle_l_module_controls";
	rename -uid "F5EA7A13-4A55-546F-3407-AEB34EA59A16";
	setAttr ".ihi" 1;
createNode blendMatrix -n "upperarm_r_fk_ctrl_space_translate_blm";
	rename -uid "ABDEAC2D-47B6-7A4E-585E-41B150773ACA";
	setAttr -s 3 ".tgt";
createNode blendMatrix -n "upperarm_r_fk_ctrl_space_rotate_blm";
	rename -uid "890F6F86-4693-C3C9-9F91-6BB639E28819";
	setAttr -s 3 ".tgt";
createNode decomposeMatrix -n "upperarm_r_fk_ctrl_space_translate_dmm";
	rename -uid "E54FD71F-4597-D716-5B75-EDA26C56DB2A";
createNode decomposeMatrix -n "upperarm_r_fk_ctrl_space_rotate_dmm";
	rename -uid "86B7B5CE-45BB-CB7A-C4D1-37A899DFE33F";
createNode multMatrix -n "clavicle_r_cnst_mm";
	rename -uid "FAB3F445-4EAA-4B4F-EF9F-E18E2295269E";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.83733198058067726 -0.54489126928894116 -0.044369572338750218 5.1073686923478573e-19
		 0.24072256558383673 0.44034902765656836 -0.86495397580486966 -3.7467554892910582e-19
		 0.49084396778974143 0.71357286838458223 0.49988594778191636 -6.029693984296992e-19
		 -14.021319574041625 1.1335565022414187 -1.455213750218002 1;
createNode decomposeMatrix -n "clavicle_r_cnst_dmm";
	rename -uid "8756B1CD-4092-89D7-881C-208C3813CB28";
createNode multMatrix -n "body_cnst_mm4";
	rename -uid "CF506580-43F2-61F0-7E41-24A318426033";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.84152599325429256 0.47564512662199149 0.25611660664261088 0
		 -0.011431289895815102 -0.45831497163662038 0.88871632841140147 0 0.54009566586734792 -0.75080563416537671 -0.38024672439987212 0
		 -17 144.99999999999997 -1.9999999999999947 1;
createNode decomposeMatrix -n "body_cnst_dmm4";
	rename -uid "8FFA0FE9-47EF-8783-24AD-A2B9D569EA11";
createNode multMatrix -n "main_cnst_mm4";
	rename -uid "BFFC7431-41CD-5FD5-7D62-37AEC83B8A40";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.84152599325429256 0.47564512662199149 0.25611660664261088 0
		 -0.011431289895815102 -0.45831497163662038 0.88871632841140147 0 0.54009566586734792 -0.75080563416537671 -0.38024672439987212 0
		 -17 144.99999999999997 -1.9999999999999947 1;
createNode decomposeMatrix -n "main_cnst_dmm4";
	rename -uid "E0E3060A-4BF5-0E8C-AAE4-9AB428D84FC5";
createNode multMatrix -n "clavicle_r_cnst_mm1";
	rename -uid "D5FA5BE1-4B98-192D-5C9D-B0B8463EDE97";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.83733198058067737 -0.54489126928894127 -0.044369572338750246 5.1073686923478583e-19
		 0.24072256558383673 0.44034902765656836 -0.86495397580486966 -3.7467554892910582e-19
		 0.49084396778974154 0.71357286838458234 0.49988594778191642 -6.029693984296993e-19
		 -14.021319574041629 1.1335565022413903 -1.4552137502179971 1;
createNode decomposeMatrix -n "clavicle_r_cnst_dmm1";
	rename -uid "9356CF41-4862-64CA-0C20-ACA8AB479B56";
createNode multiplyDivide -n "lowerarm_r_fk_ctrl_fk_length_mdv";
	rename -uid "D49C7139-488B-087A-63B3-99BA5A762F02";
	setAttr ".i1" -type "float3" -27.331301 8.5265128e-14 9.9475983e-14 ;
createNode multiplyDivide -n "wrist_r_fk_srt_fk_length_mdv";
	rename -uid "5D0E6F43-46CF-7DBA-6C81-C59B0FC199F3";
	setAttr ".i1" -type "float3" -26.019224 -1.4210855e-14 2.2737368e-13 ;
createNode objectSet -n "arm_r_fk_controls";
	rename -uid "44809D6B-4B3E-77E2-0AE7-68AA68F25B98";
	setAttr ".ihi" 1;
	setAttr -s 2 ".dsm";
createNode multMatrix -n "hand_01_r_ik_cnst_mm";
	rename -uid "25B775E4-48EC-552C-4005-79BBC0A76B40";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.691796197821679 0.6533630757204747 -0.30746497680963519 0
		 0.47928560628373584 -0.096992736793088952 0.87228304845309146 0 0.54009566586735347 -0.7508056341653726 -0.38024672439987184 0
		 -58 115 -1 1;
createNode decomposeMatrix -n "hand_01_r_ik_cnst_dmm";
	rename -uid "2903DC56-4478-C17B-9889-EFA432D81944";
createNode blendMatrix -n "arm_r_pv_ik_ctrl_space_blm";
	rename -uid "7B060904-4429-6D61-4D00-E7B03647E46C";
	setAttr -s 4 ".tgt";
createNode decomposeMatrix -n "arm_r_pv_ik_ctrl_space_dmm";
	rename -uid "541C5977-42D0-DDE0-A1CC-199DE29F0963";
createNode multMatrix -n "clavicle_r_cnst_mm2";
	rename -uid "A0364FDC-4707-AA37-D0DA-CC8CA29A23B6";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" -0.96698755683045701 0.078176310499406459 -0.24253562503633289 -1.0842021724855034e-19
		 0.24174688920761417 -0.019544077624851313 -0.97014250014533154 2.7105054312137611e-20
		 -0.080582296402537903 -0.9967479588674828 8.4345837181264193e-17 8.6736173798840355e-19
		 -60.845557720247733 3.1040591443455696 41.709227486171145 1;
createNode decomposeMatrix -n "clavicle_r_cnst_dmm2";
	rename -uid "40191B5F-47AF-E772-685E-85AE002D528A";
createNode multMatrix -n "body_cnst_mm5";
	rename -uid "83E87307-4BE7-EF18-F98F-A2BF63EC6EB5";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" -1 1.2246467991473532e-16 0 0 0 0 1 0 1.2246467991473532e-16 1 0 0
		 -51.963587537224626 146.8091101506601 -55.233784506405918 1;
createNode decomposeMatrix -n "body_cnst_dmm5";
	rename -uid "AF0C94E5-45A6-466B-CC98-E09A7A143354";
createNode multMatrix -n "main_cnst_mm5";
	rename -uid "DB89E583-4573-3EC9-C541-62AAB32FEC2A";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" -1 1.2246467991473532e-16 0 0 0 0 1 0 1.2246467991473532e-16 1 0 0
		 -51.963587537224626 146.8091101506601 -55.233784506405918 1;
createNode decomposeMatrix -n "main_cnst_dmm5";
	rename -uid "42E4D557-4804-10B0-83DF-A7B1C651C486";
createNode multMatrix -n "hand_01_r_ik_cnst_mm1";
	rename -uid "98623C06-49C4-F979-25F6-3EBFE8B1C3C5";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" -1 1.2246467991473532e-16 0 0 0 0 1 0 1.2246467991473532e-16 1 0 0
		 -51.963587537224626 146.8091101506601 -55.233784506405918 1;
createNode decomposeMatrix -n "hand_01_r_ik_cnst_dmm1";
	rename -uid "0ECB42B9-4EF5-F7BC-6963-AAA240955ECC";
createNode multMatrix -n "clavicle_r_cnst_mm3";
	rename -uid "CBB0B79E-466C-4496-9054-168CB278AE1B";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.83733198058067737 -0.54489126928894127 -0.044369572338750246 5.1073686923478583e-19
		 0.2407225655838367 0.44034902765656836 -0.86495397580486966 -3.7467554892910582e-19
		 0.49084396778974154 0.71357286838458234 0.49988594778191642 -6.029693984296993e-19
		 -14.021319574041629 1.1335565022413903 -1.4552137502179971 1;
createNode decomposeMatrix -n "clavicle_r_cnst_dmm3";
	rename -uid "AD1FD98D-43E7-4AEF-4CBC-069A6A5CFFEE";
createNode multMatrix -n "clavicle_r_jo_cnst_mm";
	rename -uid "893B57DF-459F-D863-5E64-1C817117F614";
	setAttr -s 2 ".i";
	setAttr ".i[1]" -type "matrix" 0.84152599325429256 -0.011431289895815168 0.54009566586734803 0
		 0.47564512662199154 -0.45831497163662016 -0.75080563416537682 0 0.25611660664261082 0.88871632841140114 -0.38024672439987217 0
		 0 0 0 1;
createNode decomposeMatrix -n "clavicle_r_jo_cnst_dmm";
	rename -uid "599F359F-43A5-82BF-C042-6FBBF60FE026";
createNode multMatrix -n "arm_01_r_ik_stretch_mm";
	rename -uid "08567917-427B-4105-0EA4-BA8FD7E436A8";
	setAttr -s 2 ".i";
createNode decomposeMatrix -n "arm_01_r_ik_stretch_dmm";
	rename -uid "95078F16-4DB4-0F6B-D652-0B957B0C9333";
createNode distanceBetween -n "arm_01_r_ik_stretch_dist";
	rename -uid "0F6BB0EF-44B0-2255-7617-6A9E2B54460E";
createNode plusMinusAverage -n "arm_01_r_ik_stretch_length_pma";
	rename -uid "F6410DE5-4A63-CC46-6EE9-59A04183DE7E";
	setAttr -s 2 ".i1";
	setAttr -s 2 ".i1";
createNode multDoubleLinear -n "arm_02_r_ik_stretch_length_mdl";
	rename -uid "14305002-4AA7-F074-0AE5-6881B3C8408C";
	setAttr ".i1" 27.331300737432919;
createNode multDoubleLinear -n "arm_03_r_ik_stretch_length_mdl";
	rename -uid "DA47F8D5-459F-4787-C74D-F090DCF5A009";
	setAttr ".i1" 26.019223662515337;
createNode multiplyDivide -n "arm_01_r_ik_stretch_ratio_mdv";
	rename -uid "E97CF00E-40F4-CAD9-E575-71A5DCDE9196";
	setAttr ".op" 2;
createNode condition -n "arm_01_r_ik_stretch_ratio_cnd";
	rename -uid "DDE2769E-415F-9252-181C-E8AE5D0218CE";
	setAttr ".op" 2;
	setAttr ".st" 1;
createNode blendTwoAttr -n "arm_01_r_ik_stretch_factor_bla";
	rename -uid "0A92F86B-4E59-8F50-7032-D88EB63C88EC";
	setAttr -s 2 ".i[0:1]"  1 1;
createNode multDoubleLinear -n "arm_02_r_ik_stretch_scale_mdl";
	rename -uid "E5C8D9DA-4099-68E3-9916-3AA6778E0ED5";
createNode multiplyDivide -n "arm_02_r_ik_stretch_translate_mdv";
	rename -uid "1AF958FE-477D-E684-9B62-2EB9DF9249C1";
	setAttr ".i1" -type "float3" -27.331301 2.8421709e-14 4.2632564e-14 ;
createNode multDoubleLinear -n "arm_03_r_ik_stretch_scale_mdl";
	rename -uid "E1C68F50-44C9-1E88-92E5-3487DBA3481A";
createNode multiplyDivide -n "arm_03_r_ik_stretch_translate_mdv";
	rename -uid "15578CD3-48D7-42B6-41F5-E4B6947553CB";
	setAttr ".i1" -type "float3" -26.019224 -1.4210855e-14 8.5265128e-14 ;
createNode blendMatrix -n "arm_01_r_ikfk_ikfk_tmp_blm";
	rename -uid "91DB2165-4954-26F9-D81F-D79569DF6503";
createNode decomposeMatrix -n "arm_01_r_ikfk_dmm";
	rename -uid "5CDE6F6A-4F34-BA51-396D-CB8E7A226EB1";
createNode blendMatrix -n "arm_02_r_ikfk_ikfk_tmp_blm";
	rename -uid "DB28474D-41BD-E680-818E-8FAE8F8B6E9A";
createNode decomposeMatrix -n "arm_02_r_ikfk_dmm";
	rename -uid "6A5ADFE5-4369-5B2F-3FA2-4DADF309E52A";
createNode blendMatrix -n "arm_03_r_ikfk_ikfk_tmp_blm";
	rename -uid "E2B21ACF-4FD8-2940-DF0A-3B8E80D20CAC";
createNode decomposeMatrix -n "arm_03_r_ikfk_dmm";
	rename -uid "A00A0A19-4B67-CCA8-6977-3683ECBEE696";
createNode multMatrix -n "arm_01_r_ik_cnst_mm";
	rename -uid "C06E0695-4A52-22CD-E91F-C6AD45E877FC";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000013 -2.5809567927304045e-08 7.6327832942979512e-16 0
		 2.5809568343637679e-08 0.99999999999999889 -1.1102230246251565e-16 0 2.7755575615628914e-17 2.7755575615628914e-16 0.99999999999999867 0
		 -3.5527136788005009e-14 2.8421709430404007e-14 4.2632564145606011e-14 1;
createNode decomposeMatrix -n "arm_01_r_ik_cnst_dmm";
	rename -uid "622055F3-4F41-DB85-4F5D-029A0798A420";
createNode multMatrix -n "upperarm_r_fk_cnst_mm";
	rename -uid "19DBF76F-43BC-DA20-9FA6-CE87D9D07186";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000022 -2.1094237467877974e-15 -3.3861802251067274e-15 0
		 1.6375789613221059e-15 0.99999999999999933 8.3266726846886741e-16 0 2.4702462297909733e-15 -6.106226635438361e-16 0.99999999999999856 0
		 -2.1316282072803006e-14 2.8421709430404007e-14 5.6843418860808015e-14 1;
createNode decomposeMatrix -n "upperarm_r_fk_cnst_dmm";
	rename -uid "DCAC57B3-4D62-0464-79F5-B5BF30A05769";
createNode multMatrix -n "arm_02_r_ik_cnst_mm";
	rename -uid "C491A7A2-44C3-C363-772B-488D0C2C2663";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000004 2.1599547095352278e-08 5.6898930012039273e-16 0
		 -2.1599545207973136e-08 0.99999999999999989 2.2204460492503131e-16 0 -7.3552275381416621e-16 -1.1102230246251565e-16 0.99999999999999878 0
		 -4.111581475285675e-07 5.7319697077673482e-07 -2.8421709430404007e-14 1;
createNode decomposeMatrix -n "arm_02_r_ik_cnst_dmm";
	rename -uid "277DC33D-4361-B5C4-BFAC-F4B90B34AF5C";
createNode multMatrix -n "lowerarm_r_fk_cnst_mm";
	rename -uid "CCE82F6E-4156-3FE2-4548-789636A55144";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000004 -2.2204460492503131e-16 -3.4972025275692431e-15 0
		 2.7200464103316335e-15 1.0000000000000004 -9.4368957093138306e-16 0 3.6221026178395732e-15 1.3322676295501878e-15 1.0000000000000002 0
		 -1.5952892340465041e-09 -1.1375931308066356e-09 7.1054273576010019e-14 1;
createNode decomposeMatrix -n "lowerarm_r_fk_cnst_dmm";
	rename -uid "10F80E11-4A9F-2EFB-0A1B-3286951E3E91";
createNode multMatrix -n "arm_03_r_ik_cnst_mm";
	rename -uid "D3AA004E-4678-5660-AFBA-5CA1158B2B9F";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000007 2.1599547206374581e-08 4.8572257327350599e-16 0
		 -2.159954493041738e-08 0.99999999999999967 0 0 -6.2450045135165055e-16 -1.1102230246251565e-16 0.99999999999999845 0
		 9.3196590000843571e-08 1.1193520776942023e-08 1.4210854715202004e-14 1;
createNode decomposeMatrix -n "arm_03_r_ik_cnst_dmm";
	rename -uid "4EAAD712-4092-646A-4A54-CA8641F1EB17";
createNode multMatrix -n "wrist_r_fk_cnst_mm";
	rename -uid "68225F78-48F7-3A81-AD16-0D9219FDDE1F";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000011 -2.2204460492503131e-16 -3.3029134982598407e-15 0
		 2.6090241078691179e-15 1.0000000000000007 -8.8817841970012523e-16 0 3.4416913763379853e-15 1.2212453270876722e-15 1.0000000000000002 0
		 5.0275945540079192e-07 -1.1375718145245628e-09 1.1368683772161603e-13 1;
createNode decomposeMatrix -n "wrist_r_fk_cnst_dmm";
	rename -uid "863D83A1-4FA2-3B6B-737B-86B4EA2F0FE6";
createNode objectSet -n "arm_r_module_controls";
	rename -uid "7A194A8B-4872-57CF-E988-63B091F23CA9";
	setAttr ".ihi" 1;
	setAttr -s 3 ".dsm";
createNode blendMatrix -n "upperarm_l_fk_ctrl_space_translate_blm";
	rename -uid "6BAB94CF-4354-C64A-FE53-02A82A52063C";
	setAttr -s 3 ".tgt";
createNode blendMatrix -n "upperarm_l_fk_ctrl_space_rotate_blm";
	rename -uid "01214E3A-4085-D63B-7D6F-889F85445F15";
	setAttr -s 3 ".tgt";
createNode decomposeMatrix -n "upperarm_l_fk_ctrl_space_translate_dmm";
	rename -uid "06844688-497F-6728-F7A8-03924A481601";
createNode decomposeMatrix -n "upperarm_l_fk_ctrl_space_rotate_dmm";
	rename -uid "82A6E877-4AAE-F422-3C94-6182D2D562DF";
createNode multMatrix -n "clavicle_l_cnst_mm";
	rename -uid "4F5BBA15-48DE-18E7-BC74-F6837759F669";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.83733198058067737 -0.54489126928894194 -0.044369572338750385 0
		 0.24072256558383676 0.4403490276565652 -0.86495397580486977 0 0.49084396778974176 0.71357286838458467 0.49988594778191708 0
		 14.021319574041625 -1.1335565022413903 1.4552137502179907 1;
createNode decomposeMatrix -n "clavicle_l_cnst_dmm";
	rename -uid "9639F4BB-4D9A-E4CB-1ABE-4ABE0E600E1F";
createNode multMatrix -n "body_cnst_mm6";
	rename -uid "9688BC70-43D7-2B42-2762-B283F076EE1F";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.84152599325429256 -0.47564512662199165 -0.25611660664261099 0
		 -0.011431289895814906 0.45831497163662044 -0.88871632841140125 0 0.54009566586734814 0.75080563416537671 0.3802467243998725 0
		 16.999999999999993 145 -2.0000000000000053 1;
createNode decomposeMatrix -n "body_cnst_dmm6";
	rename -uid "AF72BDCC-40ED-0FB5-5C67-A2A5378C10E4";
createNode multMatrix -n "main_cnst_mm6";
	rename -uid "A6C224A1-4C1B-D1D4-102C-588BD940F74A";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.84152599325429256 -0.47564512662199165 -0.25611660664261099 0
		 -0.011431289895814906 0.45831497163662044 -0.88871632841140125 0 0.54009566586734814 0.75080563416537671 0.3802467243998725 0
		 16.999999999999993 145 -2.0000000000000053 1;
createNode decomposeMatrix -n "main_cnst_dmm6";
	rename -uid "B612F3F4-405D-D1B0-A051-1E8483C4D707";
createNode multMatrix -n "clavicle_l_cnst_mm1";
	rename -uid "62572106-41D5-CE64-F0BE-6E8088814EFC";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.83733198058067737 -0.54489126928894194 -0.044369572338750385 0
		 0.24072256558383678 0.44034902765656525 -0.86495397580486988 0 0.49084396778974176 0.71357286838458467 0.49988594778191708 0
		 14.021319574041629 -1.1335565022413903 1.4552137502179978 1;
createNode decomposeMatrix -n "clavicle_l_cnst_dmm1";
	rename -uid "C7EB8302-4992-A291-2E58-319AB6AC3752";
createNode multiplyDivide -n "lowerarm_l_fk_ctrl_fk_length_mdv";
	rename -uid "7F047225-4534-11D3-BA8B-348CE1FFDD14";
	setAttr ".i1" -type "float3" 27.331301 -8.5265128e-14 -7.1054274e-14 ;
createNode multiplyDivide -n "wrist_l_fk_srt_fk_length_mdv";
	rename -uid "7BDA405A-48D7-7CAF-6471-349E63CC0536";
	setAttr ".i1" -type "float3" 26.019224 2.1316282e-14 -2.5579538e-13 ;
createNode objectSet -n "arm_l_fk_controls";
	rename -uid "C7323B30-475C-1D41-68DF-61AF089F0FCF";
	setAttr ".ihi" 1;
	setAttr -s 2 ".dsm";
createNode multMatrix -n "hand_01_l_ik_cnst_mm";
	rename -uid "949DCD83-4913-D90E-3079-6B9ED075DFED";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.691796197821679 -0.6533630757204747 0.30746497680963519 0
		 0.47928560628373584 0.096992736793088952 -0.87228304845309146 0 0.54009566586735347 0.7508056341653726 0.38024672439987184 0
		 58 115 -1 1;
createNode decomposeMatrix -n "hand_01_l_ik_cnst_dmm";
	rename -uid "3BABFD04-47C9-AA9B-3046-45A8658378B1";
createNode blendMatrix -n "arm_l_pv_ik_ctrl_space_blm";
	rename -uid "FBD41450-48E5-077D-F5A5-379944615273";
	setAttr -s 4 ".tgt";
createNode decomposeMatrix -n "arm_l_pv_ik_ctrl_space_dmm";
	rename -uid "037AA2ED-408C-4B62-5A2E-969D42830F68";
createNode multMatrix -n "clavicle_l_cnst_mm2";
	rename -uid "DB203B6E-4D7B-550E-BC6B-74B8494914B2";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.96698755683045712 -0.078176310499405668 0.242535625036333 0
		 0.24174688920761397 -0.01954407762485522 -0.97014250014533199 0 0.080582296402538153 0.99674795886748346 5.2041704279304213e-18 0
		 60.845557720247726 -3.1040591443456833 -41.709227486171152 1;
createNode decomposeMatrix -n "clavicle_l_cnst_dmm2";
	rename -uid "9C125DAB-4DB5-0E05-87F1-45A2C93539F9";
createNode multMatrix -n "body_cnst_mm7";
	rename -uid "89947712-44CD-5EB3-3ABB-7089D8F22288";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 0 0 0 0 0 -1 0 0 1 0 0 51.963587537224626 146.8091101506601 -55.233784506405918 1;
createNode decomposeMatrix -n "body_cnst_dmm7";
	rename -uid "9FDCC86A-4BA0-7F3A-C3A3-7CBBB75D6B80";
createNode multMatrix -n "main_cnst_mm7";
	rename -uid "CD41E193-4795-FD2C-F410-FDAA4C316783";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 0 0 0 0 0 -1 0 0 1 0 0 51.963587537224626 146.8091101506601 -55.233784506405918 1;
createNode decomposeMatrix -n "main_cnst_dmm7";
	rename -uid "F6888F78-495C-CF6D-F456-A184CEA12B99";
createNode multMatrix -n "hand_01_l_ik_cnst_mm1";
	rename -uid "533C9DB3-40A5-CAD9-D71F-6CB06BE64512";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1 0 0 0 0 0 -1 0 0 1 0 0 51.963587537224626 146.8091101506601 -55.233784506405918 1;
createNode decomposeMatrix -n "hand_01_l_ik_cnst_dmm1";
	rename -uid "5B720611-4434-F606-A25C-2B878A3B21CC";
createNode multMatrix -n "clavicle_l_cnst_mm3";
	rename -uid "F5573D22-4F38-F975-762E-47A8C3DD882C";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 0.83733198058067715 -0.54489126928894205 -0.044369572338750468 0
		 0.24072256558383692 0.44034902765656558 -0.86495397580486977 0 0.49084396778974193 0.71357286838458434 0.49988594778191719 0
		 14.021319574041629 -1.1335565022413903 1.4552137502179978 1;
createNode decomposeMatrix -n "clavicle_l_cnst_dmm3";
	rename -uid "52FE87A1-454A-2025-E431-909D32F91377";
createNode multMatrix -n "clavicle_l_jo_cnst_mm";
	rename -uid "A6B04676-4807-684C-A1FB-9ABA8A7B3B5C";
	setAttr -s 2 ".i";
	setAttr ".i[1]" -type "matrix" 0.84152599325429245 -0.01143128989581477 0.54009566586734836 0
		 -0.47564512662199177 0.45831497163662072 0.75080563416537627 0 -0.25611660664261104 -0.88871632841140102 0.38024672439987262 0
		 0 0 0 1;
createNode decomposeMatrix -n "clavicle_l_jo_cnst_dmm";
	rename -uid "CB9F69A5-46F8-36EA-62D0-2F8095D8A0CF";
createNode multMatrix -n "arm_01_l_ik_stretch_mm";
	rename -uid "65CF96F2-4768-FA1D-19CC-BE81B8622D53";
	setAttr -s 2 ".i";
createNode decomposeMatrix -n "arm_01_l_ik_stretch_dmm";
	rename -uid "631F5D0F-4245-DC62-E319-708819A04B63";
createNode distanceBetween -n "arm_01_l_ik_stretch_dist";
	rename -uid "8CEE0C84-4D4E-B1B1-F304-BE9E52918413";
createNode plusMinusAverage -n "arm_01_l_ik_stretch_length_pma";
	rename -uid "59674F18-4495-DBE4-4DBD-08A48EFBD190";
	setAttr -s 2 ".i1";
	setAttr -s 2 ".i1";
createNode multDoubleLinear -n "arm_02_l_ik_stretch_length_mdl";
	rename -uid "77148874-4D1F-FCF3-6662-68B4CD72605A";
	setAttr ".i1" 27.33130073743289;
createNode multDoubleLinear -n "arm_03_l_ik_stretch_length_mdl";
	rename -uid "152F94E8-431A-F786-538B-FDBD2E828F6B";
	setAttr ".i1" 26.019223662515387;
createNode multiplyDivide -n "arm_01_l_ik_stretch_ratio_mdv";
	rename -uid "8DE6D4EE-4B09-F830-ACA4-228A5D9248A9";
	setAttr ".op" 2;
createNode condition -n "arm_01_l_ik_stretch_ratio_cnd";
	rename -uid "3A31629F-4F13-5C7B-E11D-FF9137E1EFE9";
	setAttr ".op" 2;
	setAttr ".st" 1;
createNode blendTwoAttr -n "arm_01_l_ik_stretch_factor_bla";
	rename -uid "8FD05230-4FE2-27BF-144F-42BE8BB2F401";
	setAttr -s 2 ".i[0:1]"  1 1;
createNode multDoubleLinear -n "arm_02_l_ik_stretch_scale_mdl";
	rename -uid "71BA4048-481D-00BF-DD10-BE84C2E00DA8";
createNode multiplyDivide -n "arm_02_l_ik_stretch_translate_mdv";
	rename -uid "B7C7E72E-4904-C45A-D4E0-B480F5136C65";
	setAttr ".i1" -type "float3" 27.331301 0 1.4210855e-14 ;
createNode multDoubleLinear -n "arm_03_l_ik_stretch_scale_mdl";
	rename -uid "C1058054-4509-C390-1ABF-9C9516762EA0";
createNode multiplyDivide -n "arm_03_l_ik_stretch_translate_mdv";
	rename -uid "58133DD0-4160-364A-8A5C-348B88E5D887";
	setAttr ".i1" -type "float3" 26.019224 0 -1.9895197e-13 ;
createNode blendMatrix -n "arm_01_l_ikfk_ikfk_tmp_blm";
	rename -uid "96512C4D-4CB0-7199-382F-14B74F21A9A9";
createNode decomposeMatrix -n "arm_01_l_ikfk_dmm";
	rename -uid "A13EA589-4D4D-7CEE-1557-C8B36E4ED963";
createNode blendMatrix -n "arm_02_l_ikfk_ikfk_tmp_blm";
	rename -uid "F61E04DE-48CF-E40D-CAB7-82BD8EF3B03E";
createNode decomposeMatrix -n "arm_02_l_ikfk_dmm";
	rename -uid "147EBC5A-4C98-FF9C-478B-5D83A0E1E5D0";
createNode blendMatrix -n "arm_03_l_ikfk_ikfk_tmp_blm";
	rename -uid "03C59860-4C3F-48D5-C7EC-BE9842D1C098";
createNode decomposeMatrix -n "arm_03_l_ikfk_dmm";
	rename -uid "CA202CED-48F0-4717-75C0-8987F9A38405";
createNode multMatrix -n "arm_01_l_ik_cnst_mm";
	rename -uid "74D2A649-41FD-DB7E-E2C2-C8ADBE7E464B";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000011 -2.5809568315882103e-08 -9.7144514654701197e-17 0
		 2.5809568454659981e-08 1.0000000000000007 -4.4408920985006262e-16 0 -3.7470027081099033e-16 3.3306690738754696e-16 0.99999999999999734 0
		 2.8421709430404007e-14 -4.2632564145606011e-14 -5.6843418860808015e-14 1;
createNode decomposeMatrix -n "arm_01_l_ik_cnst_dmm";
	rename -uid "817477BC-4DBF-0A03-02F3-AAAE95346549";
createNode multMatrix -n "upperarm_l_fk_cnst_mm";
	rename -uid "20FDD423-40FA-9AC9-111B-2B8CADF5D28C";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000016 -1.7486012637846216e-15 -2.7616797737550769e-15 0
		 1.609823385706477e-15 1.0000000000000007 2.2204460492503131e-15 0 2.4424906541753444e-15 -2.2759572004815709e-15 0.99999999999999722 0
		 2.8421709430404007e-14 -2.8421709430404007e-14 -4.2632564145606011e-14 1;
createNode decomposeMatrix -n "upperarm_l_fk_cnst_dmm";
	rename -uid "F33CED01-44D1-C034-18BC-C5BD923304F1";
createNode multMatrix -n "arm_02_l_ik_cnst_mm";
	rename -uid "03352F19-4A25-80FB-D5B3-ECA15D825730";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000018 2.1599546762285371e-08 -8.3266726846886741e-17 0
		 -2.1599546595751917e-08 1.0000000000000009 -2.7755575615628914e-16 0 9.7144514654701197e-17 1.6653345369377348e-16 0.999999999999997 0
		 4.11158197266559e-07 -5.7319702762015368e-07 -9.9475983006414026e-14 1;
createNode decomposeMatrix -n "arm_02_l_ik_cnst_dmm";
	rename -uid "C536149E-4475-2751-4154-E28DD418B6DA";
createNode multMatrix -n "lowerarm_l_fk_cnst_mm";
	rename -uid "BA35167C-4281-17D4-ABA2-01BC0D265599";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000004 5.5511151231257827e-17 -3.4972025275692431e-15 0
		 7.7715611723760958e-16 1.0000000000000002 2.2204460492503131e-16 0 3.7886360715333467e-15 -3.8857805861880479e-16 1.0000000000000002 0
		 1.5952323906276433e-09 1.1375931308066356e-09 -5.6843418860808015e-14 1;
createNode decomposeMatrix -n "lowerarm_l_fk_cnst_dmm";
	rename -uid "8FBA585A-429A-7AAD-1622-9186FD0B88E7";
createNode multMatrix -n "arm_03_l_ik_cnst_mm";
	rename -uid "52D2D3B4-4604-E862-E9F7-559C359AD5AB";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000018 2.1599546928818825e-08 1.3877787807814457e-16 0
		 -2.1599546540240766e-08 1.0000000000000011 -3.3306690738754696e-16 0 -1.3877787807814457e-17 1.6653345369377348e-16 0.99999999999999678 0
		 -9.319653315742471e-08 -1.1193584725788241e-08 -1.4210854715202004e-14 1;
createNode decomposeMatrix -n "arm_03_l_ik_cnst_dmm";
	rename -uid "1248EEA2-4997-4148-39E0-CEBE77C9D79A";
createNode multMatrix -n "wrist_l_fk_cnst_mm";
	rename -uid "1316FD92-4408-05C4-A8DA-37A844A4696A";
	setAttr -s 3 ".i";
	setAttr ".i[0]" -type "matrix" 1.0000000000000004 -1.1102230246251565e-16 -3.8719027983802334e-15 0
		 8.8817841970012523e-16 1.0000000000000002 2.7755575615628914e-16 0 3.5804692544161298e-15 -4.4408920985006262e-16 1 0
		 -5.0275950513878342e-07 1.1375718145245628e-09 -4.2632564145606011e-14 1;
createNode decomposeMatrix -n "wrist_l_fk_cnst_dmm";
	rename -uid "A1CE909D-4F64-E3B5-F6F2-A49430EA6A9C";
createNode objectSet -n "arm_l_module_controls";
	rename -uid "EBFC2D65-4CE7-AAB6-A2AB-5A852D735804";
	setAttr ".ihi" 1;
	setAttr -s 3 ".dsm";
createNode script -n "uiConfigurationScriptNode";
	rename -uid "EF559701-4132-E5E3-01C4-5DA36FCF3502";
	setAttr ".b" -type "string" "// Maya Mel UI Configuration File.\n// No UI generated in batch mode.\n";
	setAttr ".st" 3;
createNode script -n "sceneConfigurationScriptNode";
	rename -uid "B3B30EE8-4001-D1E2-EE57-FFA4053C2E42";
	setAttr ".b" -type "string" "playbackOptions -min 1 -max 120 -ast 1 -aet 200 ";
	setAttr ".st" 6;
select -ne :time1;
	setAttr ".o" 1;
	setAttr ".unw" 1;
select -ne :hardwareRenderingGlobals;
	setAttr ".otfna" -type "stringArray" 22 "NURBS Curves" "NURBS Surfaces" "Polygons" "Subdiv Surface" "Particles" "Particle Instance" "Fluids" "Strokes" "Image Planes" "UI" "Lights" "Cameras" "Locators" "Joints" "IK Handles" "Deformers" "Motion Trails" "Components" "Hair Systems" "Follicles" "Misc. UI" "Ornaments"  ;
	setAttr ".otfva" -type "Int32Array" 22 0 1 1 1 1 1
		 1 1 1 0 0 0 0 0 0 0 0 0
		 0 0 0 0 ;
	setAttr ".fprt" yes;
select -ne :renderPartition;
	setAttr -s 2 ".st";
select -ne :renderGlobalsList1;
select -ne :defaultShaderList1;
	setAttr -s 5 ".s";
select -ne :postProcessList1;
	setAttr -s 2 ".p";
select -ne :defaultRenderingList1;
select -ne :initialShadingGroup;
	setAttr ".ro" yes;
select -ne :initialParticleSE;
	setAttr ".ro" yes;
select -ne :defaultRenderGlobals;
	addAttr -ci true -h true -sn "dss" -ln "defaultSurfaceShader" -dt "string";
	setAttr ".dss" -type "string" "lambert1";
select -ne :defaultResolution;
	setAttr ".pa" 1;
select -ne :defaultColorMgtGlobals;
	setAttr ".cfe" yes;
	setAttr ".cfp" -type "string" "<MAYA_RESOURCES>/OCIO-configs/Maya2022-default/config.ocio";
	setAttr ".vtn" -type "string" "ACES 1.0 SDR-video (sRGB)";
	setAttr ".vn" -type "string" "ACES 1.0 SDR-video";
	setAttr ".dn" -type "string" "sRGB";
	setAttr ".wsn" -type "string" "ACEScg";
	setAttr ".otn" -type "string" "ACES 1.0 SDR-video (sRGB)";
	setAttr ".potn" -type "string" "ACES 1.0 SDR-video (sRGB)";
select -ne :hardwareRenderGlobals;
	setAttr ".ctrs" 256;
	setAttr ".btrs" 512;
select -ne :ikSystem;
	setAttr -s 4 ".sol";
connectAttr "global_ctrl.r_leg" "leg_r_module.ik";
connectAttr "global_ctrl.r_legReversed" "leg_r_module.fk";
connectAttr "leg_r_module.ik" "leg_r_ik.v";
connectAttr "foot_r_ik_cnst_dmm.os" "ankle_r_ik_srt_zero.s";
connectAttr "foot_r_ik_cnst_dmm.or" "ankle_r_ik_srt_zero.r";
connectAttr "foot_r_ik_cnst_dmm.ot" "ankle_r_ik_srt_zero.t";
connectAttr "leg_01_r_ik_jnt.msg" "leg_r_ik_ikh.hsj";
connectAttr "leg_r_ik_eff.hp" "leg_r_ik_ikh.hee";
connectAttr "ikRPsolver.msg" "leg_r_ik_ikh.hsv";
connectAttr "leg_r_ik_ikh_pvcns.ctx" "leg_r_ik_ikh.pvx";
connectAttr "leg_r_ik_ikh_pvcns.cty" "leg_r_ik_ikh.pvy";
connectAttr "leg_r_ik_ikh_pvcns.ctz" "leg_r_ik_ikh.pvz";
connectAttr "leg_r_ik_ikh.pim" "leg_r_ik_ikh_pvcns.cpim";
connectAttr "leg_01_r_ik_jnt.pm" "leg_r_ik_ikh_pvcns.ps";
connectAttr "leg_01_r_ik_jnt.t" "leg_r_ik_ikh_pvcns.crp";
connectAttr "leg_r_pv_ik_ctrl.t" "leg_r_ik_ikh_pvcns.tg[0].tt";
connectAttr "leg_r_pv_ik_ctrl.rp" "leg_r_ik_ikh_pvcns.tg[0].trp";
connectAttr "leg_r_pv_ik_ctrl.rpt" "leg_r_ik_ikh_pvcns.tg[0].trt";
connectAttr "leg_r_pv_ik_ctrl.pm" "leg_r_ik_ikh_pvcns.tg[0].tpm";
connectAttr "leg_r_ik_ikh_pvcns.w0" "leg_r_ik_ikh_pvcns.tg[0].tw";
connectAttr "leg_r_pv_ik_ctrl_zero_cns.ctx" "leg_r_pv_ik_ctrl_zero.tx";
connectAttr "leg_r_pv_ik_ctrl_zero_cns.cty" "leg_r_pv_ik_ctrl_zero.ty";
connectAttr "leg_r_pv_ik_ctrl_zero_cns.ctz" "leg_r_pv_ik_ctrl_zero.tz";
connectAttr "leg_r_pv_ik_ctrl_zero_cns.crx" "leg_r_pv_ik_ctrl_zero.rx";
connectAttr "leg_r_pv_ik_ctrl_zero_cns.cry" "leg_r_pv_ik_ctrl_zero.ry";
connectAttr "leg_r_pv_ik_ctrl_zero_cns.crz" "leg_r_pv_ik_ctrl_zero.rz";
connectAttr "leg_r_pv_ik_ctrl_zero_scns.csx" "leg_r_pv_ik_ctrl_zero.sx";
connectAttr "leg_r_pv_ik_ctrl_zero_scns.csy" "leg_r_pv_ik_ctrl_zero.sy";
connectAttr "leg_r_pv_ik_ctrl_zero_scns.csz" "leg_r_pv_ik_ctrl_zero.sz";
connectAttr "leg_r_pv_ik_ctrl_space_dmm.ot" "leg_r_pv_ik_ctrl_spc.t";
connectAttr "leg_r_pv_ik_ctrl_space_dmm.or" "leg_r_pv_ik_ctrl_spc.r";
connectAttr "body_cnst_dmm1.or" "leg_r_pv_ik_ctrl_body_space.r";
connectAttr "body_cnst_dmm1.ot" "leg_r_pv_ik_ctrl_body_space.t";
connectAttr "main_cnst_dmm1.or" "leg_r_pv_ik_ctrl_global_space.r";
connectAttr "main_cnst_dmm1.ot" "leg_r_pv_ik_ctrl_global_space.t";
connectAttr "foot_r_ik_cnst_dmm1.or" "leg_r_pv_ik_ctrl_foot_space.r";
connectAttr "foot_r_ik_cnst_dmm1.ot" "leg_r_pv_ik_ctrl_foot_space.t";
connectAttr "leg_r_pv_ik_ctrl_zero.ro" "leg_r_pv_ik_ctrl_zero_cns.cro";
connectAttr "leg_r_pv_ik_ctrl_zero.pim" "leg_r_pv_ik_ctrl_zero_cns.cpim";
connectAttr "leg_r_pv_ik_ctrl_zero.rp" "leg_r_pv_ik_ctrl_zero_cns.crp";
connectAttr "leg_r_pv_ik_ctrl_zero.rpt" "leg_r_pv_ik_ctrl_zero_cns.crt";
connectAttr "main_space.t" "leg_r_pv_ik_ctrl_zero_cns.tg[0].tt";
connectAttr "main_space.rp" "leg_r_pv_ik_ctrl_zero_cns.tg[0].trp";
connectAttr "main_space.rpt" "leg_r_pv_ik_ctrl_zero_cns.tg[0].trt";
connectAttr "main_space.r" "leg_r_pv_ik_ctrl_zero_cns.tg[0].tr";
connectAttr "main_space.ro" "leg_r_pv_ik_ctrl_zero_cns.tg[0].tro";
connectAttr "main_space.s" "leg_r_pv_ik_ctrl_zero_cns.tg[0].ts";
connectAttr "main_space.pm" "leg_r_pv_ik_ctrl_zero_cns.tg[0].tpm";
connectAttr "leg_r_pv_ik_ctrl_zero_cns.w0" "leg_r_pv_ik_ctrl_zero_cns.tg[0].tw";
connectAttr "leg_r_pv_ik_ctrl_zero.pim" "leg_r_pv_ik_ctrl_zero_scns.cpim";
connectAttr "main_space.s" "leg_r_pv_ik_ctrl_zero_scns.tg[0].ts";
connectAttr "main_space.pm" "leg_r_pv_ik_ctrl_zero_scns.tg[0].tpm";
connectAttr "leg_r_pv_ik_ctrl_zero_scns.w0" "leg_r_pv_ik_ctrl_zero_scns.tg[0].tw"
		;
connectAttr "pelvis_cnst_dmm1.ot" "leg_01_r_ik_jnt.t";
connectAttr "pelvis_cnst_dmm1.os" "leg_01_r_ik_jnt.s";
connectAttr "pelvis_jo_cnst_dmm.or" "leg_01_r_ik_jnt.r";
connectAttr "leg_03_r_ik_jnt.tx" "leg_r_ik_eff.tx";
connectAttr "leg_03_r_ik_jnt.ty" "leg_r_ik_eff.ty";
connectAttr "leg_03_r_ik_jnt.tz" "leg_r_ik_eff.tz";
connectAttr "leg_03_r_ik_jnt.opm" "leg_r_ik_eff.opm";
connectAttr "foot_r_ik_cnst_dmm2.os" "ankle_r_ik_footroll_srt_zero.s";
connectAttr "foot_r_ik_cnst_dmm2.or" "ankle_r_ik_footroll_srt_zero.r";
connectAttr "foot_r_ik_cnst_dmm2.ot" "ankle_r_ik_footroll_srt_zero.t";
connectAttr "leg_01_r_ik_footroll_jnt.msg" "leg_r_ik_footroll_ikh.hsj";
connectAttr "leg_r_ik_footroll_eff.hp" "leg_r_ik_footroll_ikh.hee";
connectAttr "ikRPsolver.msg" "leg_r_ik_footroll_ikh.hsv";
connectAttr "leg_r_ik_footroll_ikh_pvcns.ctx" "leg_r_ik_footroll_ikh.pvx";
connectAttr "leg_r_ik_footroll_ikh_pvcns.cty" "leg_r_ik_footroll_ikh.pvy";
connectAttr "leg_r_ik_footroll_ikh_pvcns.ctz" "leg_r_ik_footroll_ikh.pvz";
connectAttr "leg_r_ik_footroll_ikh.pim" "leg_r_ik_footroll_ikh_pvcns.cpim";
connectAttr "leg_01_r_ik_footroll_jnt.pm" "leg_r_ik_footroll_ikh_pvcns.ps";
connectAttr "leg_01_r_ik_footroll_jnt.t" "leg_r_ik_footroll_ikh_pvcns.crp";
connectAttr "leg_r_pv_ik_ctrl.t" "leg_r_ik_footroll_ikh_pvcns.tg[0].tt";
connectAttr "leg_r_pv_ik_ctrl.rp" "leg_r_ik_footroll_ikh_pvcns.tg[0].trp";
connectAttr "leg_r_pv_ik_ctrl.rpt" "leg_r_ik_footroll_ikh_pvcns.tg[0].trt";
connectAttr "leg_r_pv_ik_ctrl.pm" "leg_r_ik_footroll_ikh_pvcns.tg[0].tpm";
connectAttr "leg_r_ik_footroll_ikh_pvcns.w0" "leg_r_ik_footroll_ikh_pvcns.tg[0].tw"
		;
connectAttr "pelvis_cnst_dmm2.ot" "leg_01_r_ik_footroll_jnt.t";
connectAttr "pelvis_cnst_dmm2.os" "leg_01_r_ik_footroll_jnt.s";
connectAttr "pelvis_jo_cnst_dmm1.or" "leg_01_r_ik_footroll_jnt.r";
connectAttr "leg_03_r_ik_footroll_jnt.tx" "leg_r_ik_footroll_eff.tx";
connectAttr "leg_03_r_ik_footroll_jnt.ty" "leg_r_ik_footroll_eff.ty";
connectAttr "leg_03_r_ik_footroll_jnt.tz" "leg_r_ik_footroll_eff.tz";
connectAttr "leg_03_r_ik_footroll_jnt.opm" "leg_r_ik_footroll_eff.opm";
connectAttr "leg_r_module.fk" "leg_r_fk.v";
connectAttr "pelvis_cnst_dmm.os" "upperleg_r_fk_ctrl_zero.s";
connectAttr "pelvis_cnst_dmm.or" "upperleg_r_fk_ctrl_zero.r";
connectAttr "pelvis_cnst_dmm.ot" "upperleg_r_fk_ctrl_zero.t";
connectAttr "upperleg_r_fk_ctrl_space_translate_dmm.ot" "upperleg_r_fk_ctrl_spc.t"
		;
connectAttr "upperleg_r_fk_ctrl_space_rotate_dmm.or" "upperleg_r_fk_ctrl_spc.r";
connectAttr "body_cnst_dmm.or" "upperleg_r_fk_ctrl_body_space.r";
connectAttr "body_cnst_dmm.ot" "upperleg_r_fk_ctrl_body_space.t";
connectAttr "main_cnst_dmm.or" "upperleg_r_fk_ctrl_global_space.r";
connectAttr "main_cnst_dmm.ot" "upperleg_r_fk_ctrl_global_space.t";
connectAttr "leg_r_module.ikfk" "leg_r_ikfk.v";
connectAttr "upperleg_r_fk_cnst_dmm.os" "leg_01_r_fk_srt.s";
connectAttr "upperleg_r_fk_cnst_dmm.or" "leg_01_r_fk_srt.r";
connectAttr "upperleg_r_fk_cnst_dmm.ot" "leg_01_r_fk_srt.t";
connectAttr "lowerleg_r_fk_cnst_dmm.os" "leg_02_r_fk_srt.s";
connectAttr "lowerleg_r_fk_cnst_dmm.or" "leg_02_r_fk_srt.r";
connectAttr "lowerleg_r_fk_cnst_dmm.ot" "leg_02_r_fk_srt.t";
connectAttr "ankle_r_fk_cnst_dmm.os" "leg_03_r_fk_srt.s";
connectAttr "ankle_r_fk_cnst_dmm.or" "leg_03_r_fk_srt.r";
connectAttr "ankle_r_fk_cnst_dmm.ot" "leg_03_r_fk_srt.t";
connectAttr "leg_01_r_ik_cnst_dmm.os" "leg_01_r_ik_srt.s";
connectAttr "leg_01_r_ik_cnst_dmm.or" "leg_01_r_ik_srt.r";
connectAttr "leg_01_r_ik_cnst_dmm.ot" "leg_01_r_ik_srt.t";
connectAttr "leg_02_r_ik_cnst_dmm.os" "leg_02_r_ik_srt.s";
connectAttr "leg_02_r_ik_cnst_dmm.or" "leg_02_r_ik_srt.r";
connectAttr "leg_02_r_ik_cnst_dmm.ot" "leg_02_r_ik_srt.t";
connectAttr "leg_03_r_ik_cnst_dmm.os" "leg_03_r_ik_srt.s";
connectAttr "leg_03_r_ik_cnst_dmm.or" "leg_03_r_ik_srt.r";
connectAttr "leg_03_r_ik_cnst_dmm.ot" "leg_03_r_ik_srt.t";
connectAttr "leg_01_r_ikfk_dmm.osx" "leg_01_r_ikfk_srt.sx";
connectAttr "leg_01_r_ikfk_dmm.osy" "leg_01_r_ikfk_srt.sy";
connectAttr "leg_01_r_ikfk_dmm.osz" "leg_01_r_ikfk_srt.sz";
connectAttr "leg_01_r_ikfk_dmm.orx" "leg_01_r_ikfk_srt.rx";
connectAttr "leg_01_r_ikfk_dmm.ory" "leg_01_r_ikfk_srt.ry";
connectAttr "leg_01_r_ikfk_dmm.orz" "leg_01_r_ikfk_srt.rz";
connectAttr "leg_01_r_ikfk_dmm.otx" "leg_01_r_ikfk_srt.tx";
connectAttr "leg_01_r_ikfk_dmm.oty" "leg_01_r_ikfk_srt.ty";
connectAttr "leg_01_r_ikfk_dmm.otz" "leg_01_r_ikfk_srt.tz";
connectAttr "leg_02_r_ikfk_dmm.osx" "leg_02_r_ikfk_srt.sx";
connectAttr "leg_02_r_ikfk_dmm.osy" "leg_02_r_ikfk_srt.sy";
connectAttr "leg_02_r_ikfk_dmm.osz" "leg_02_r_ikfk_srt.sz";
connectAttr "leg_02_r_ikfk_dmm.orx" "leg_02_r_ikfk_srt.rx";
connectAttr "leg_02_r_ikfk_dmm.ory" "leg_02_r_ikfk_srt.ry";
connectAttr "leg_02_r_ikfk_dmm.orz" "leg_02_r_ikfk_srt.rz";
connectAttr "leg_02_r_ikfk_dmm.otx" "leg_02_r_ikfk_srt.tx";
connectAttr "leg_02_r_ikfk_dmm.oty" "leg_02_r_ikfk_srt.ty";
connectAttr "leg_02_r_ikfk_dmm.otz" "leg_02_r_ikfk_srt.tz";
connectAttr "leg_03_r_ikfk_dmm.osx" "leg_03_r_ikfk_srt.sx";
connectAttr "leg_03_r_ikfk_dmm.osy" "leg_03_r_ikfk_srt.sy";
connectAttr "leg_03_r_ikfk_dmm.osz" "leg_03_r_ikfk_srt.sz";
connectAttr "leg_03_r_ikfk_dmm.orx" "leg_03_r_ikfk_srt.rx";
connectAttr "leg_03_r_ikfk_dmm.ory" "leg_03_r_ikfk_srt.ry";
connectAttr "leg_03_r_ikfk_dmm.orz" "leg_03_r_ikfk_srt.rz";
connectAttr "leg_03_r_ikfk_dmm.otx" "leg_03_r_ikfk_srt.tx";
connectAttr "leg_03_r_ikfk_dmm.oty" "leg_03_r_ikfk_srt.ty";
connectAttr "leg_03_r_ikfk_dmm.otz" "leg_03_r_ikfk_srt.tz";
connectAttr "leg_r_module.extra" "leg_r_extra.v";
connectAttr "global_ctrl.l_leg" "leg_l_module.ik";
connectAttr "global_ctrl.l_legReversed" "leg_l_module.fk";
connectAttr "leg_l_module.ik" "leg_l_ik.v";
connectAttr "foot_l_ik_cnst_dmm.os" "ankle_l_ik_srt_zero.s";
connectAttr "foot_l_ik_cnst_dmm.or" "ankle_l_ik_srt_zero.r";
connectAttr "foot_l_ik_cnst_dmm.ot" "ankle_l_ik_srt_zero.t";
connectAttr "leg_01_l_ik_jnt.msg" "leg_l_ik_ikh.hsj";
connectAttr "leg_l_ik_eff.hp" "leg_l_ik_ikh.hee";
connectAttr "ikRPsolver.msg" "leg_l_ik_ikh.hsv";
connectAttr "leg_l_ik_ikh_pvcns.ctx" "leg_l_ik_ikh.pvx";
connectAttr "leg_l_ik_ikh_pvcns.cty" "leg_l_ik_ikh.pvy";
connectAttr "leg_l_ik_ikh_pvcns.ctz" "leg_l_ik_ikh.pvz";
connectAttr "leg_l_ik_ikh.pim" "leg_l_ik_ikh_pvcns.cpim";
connectAttr "leg_01_l_ik_jnt.pm" "leg_l_ik_ikh_pvcns.ps";
connectAttr "leg_01_l_ik_jnt.t" "leg_l_ik_ikh_pvcns.crp";
connectAttr "leg_l_pv_ik_ctrl.t" "leg_l_ik_ikh_pvcns.tg[0].tt";
connectAttr "leg_l_pv_ik_ctrl.rp" "leg_l_ik_ikh_pvcns.tg[0].trp";
connectAttr "leg_l_pv_ik_ctrl.rpt" "leg_l_ik_ikh_pvcns.tg[0].trt";
connectAttr "leg_l_pv_ik_ctrl.pm" "leg_l_ik_ikh_pvcns.tg[0].tpm";
connectAttr "leg_l_ik_ikh_pvcns.w0" "leg_l_ik_ikh_pvcns.tg[0].tw";
connectAttr "leg_l_pv_ik_ctrl_zero_cns.ctx" "leg_l_pv_ik_ctrl_zero.tx";
connectAttr "leg_l_pv_ik_ctrl_zero_cns.cty" "leg_l_pv_ik_ctrl_zero.ty";
connectAttr "leg_l_pv_ik_ctrl_zero_cns.ctz" "leg_l_pv_ik_ctrl_zero.tz";
connectAttr "leg_l_pv_ik_ctrl_zero_cns.crx" "leg_l_pv_ik_ctrl_zero.rx";
connectAttr "leg_l_pv_ik_ctrl_zero_cns.cry" "leg_l_pv_ik_ctrl_zero.ry";
connectAttr "leg_l_pv_ik_ctrl_zero_cns.crz" "leg_l_pv_ik_ctrl_zero.rz";
connectAttr "leg_l_pv_ik_ctrl_zero_scns.csx" "leg_l_pv_ik_ctrl_zero.sx";
connectAttr "leg_l_pv_ik_ctrl_zero_scns.csy" "leg_l_pv_ik_ctrl_zero.sy";
connectAttr "leg_l_pv_ik_ctrl_zero_scns.csz" "leg_l_pv_ik_ctrl_zero.sz";
connectAttr "leg_l_pv_ik_ctrl_space_dmm.ot" "leg_l_pv_ik_ctrl_spc.t";
connectAttr "leg_l_pv_ik_ctrl_space_dmm.or" "leg_l_pv_ik_ctrl_spc.r";
connectAttr "body_cnst_dmm3.or" "leg_l_pv_ik_ctrl_body_space.r";
connectAttr "body_cnst_dmm3.ot" "leg_l_pv_ik_ctrl_body_space.t";
connectAttr "main_cnst_dmm3.or" "leg_l_pv_ik_ctrl_global_space.r";
connectAttr "main_cnst_dmm3.ot" "leg_l_pv_ik_ctrl_global_space.t";
connectAttr "foot_l_ik_cnst_dmm1.or" "leg_l_pv_ik_ctrl_foot_space.r";
connectAttr "foot_l_ik_cnst_dmm1.ot" "leg_l_pv_ik_ctrl_foot_space.t";
connectAttr "leg_l_pv_ik_ctrl_zero.ro" "leg_l_pv_ik_ctrl_zero_cns.cro";
connectAttr "leg_l_pv_ik_ctrl_zero.pim" "leg_l_pv_ik_ctrl_zero_cns.cpim";
connectAttr "leg_l_pv_ik_ctrl_zero.rp" "leg_l_pv_ik_ctrl_zero_cns.crp";
connectAttr "leg_l_pv_ik_ctrl_zero.rpt" "leg_l_pv_ik_ctrl_zero_cns.crt";
connectAttr "main_space.t" "leg_l_pv_ik_ctrl_zero_cns.tg[0].tt";
connectAttr "main_space.rp" "leg_l_pv_ik_ctrl_zero_cns.tg[0].trp";
connectAttr "main_space.rpt" "leg_l_pv_ik_ctrl_zero_cns.tg[0].trt";
connectAttr "main_space.r" "leg_l_pv_ik_ctrl_zero_cns.tg[0].tr";
connectAttr "main_space.ro" "leg_l_pv_ik_ctrl_zero_cns.tg[0].tro";
connectAttr "main_space.s" "leg_l_pv_ik_ctrl_zero_cns.tg[0].ts";
connectAttr "main_space.pm" "leg_l_pv_ik_ctrl_zero_cns.tg[0].tpm";
connectAttr "leg_l_pv_ik_ctrl_zero_cns.w0" "leg_l_pv_ik_ctrl_zero_cns.tg[0].tw";
connectAttr "leg_l_pv_ik_ctrl_zero.pim" "leg_l_pv_ik_ctrl_zero_scns.cpim";
connectAttr "main_space.s" "leg_l_pv_ik_ctrl_zero_scns.tg[0].ts";
connectAttr "main_space.pm" "leg_l_pv_ik_ctrl_zero_scns.tg[0].tpm";
connectAttr "leg_l_pv_ik_ctrl_zero_scns.w0" "leg_l_pv_ik_ctrl_zero_scns.tg[0].tw"
		;
connectAttr "pelvis_cnst_dmm4.ot" "leg_01_l_ik_jnt.t";
connectAttr "pelvis_cnst_dmm4.os" "leg_01_l_ik_jnt.s";
connectAttr "pelvis_jo_cnst_dmm2.or" "leg_01_l_ik_jnt.r";
connectAttr "leg_03_l_ik_jnt.tx" "leg_l_ik_eff.tx";
connectAttr "leg_03_l_ik_jnt.ty" "leg_l_ik_eff.ty";
connectAttr "leg_03_l_ik_jnt.tz" "leg_l_ik_eff.tz";
connectAttr "leg_03_l_ik_jnt.opm" "leg_l_ik_eff.opm";
connectAttr "foot_l_ik_cnst_dmm2.os" "ankle_l_ik_footroll_srt_zero.s";
connectAttr "foot_l_ik_cnst_dmm2.or" "ankle_l_ik_footroll_srt_zero.r";
connectAttr "foot_l_ik_cnst_dmm2.ot" "ankle_l_ik_footroll_srt_zero.t";
connectAttr "leg_01_l_ik_footroll_jnt.msg" "leg_l_ik_footroll_ikh.hsj";
connectAttr "leg_l_ik_footroll_eff.hp" "leg_l_ik_footroll_ikh.hee";
connectAttr "ikRPsolver.msg" "leg_l_ik_footroll_ikh.hsv";
connectAttr "leg_l_ik_footroll_ikh_pvcns.ctx" "leg_l_ik_footroll_ikh.pvx";
connectAttr "leg_l_ik_footroll_ikh_pvcns.cty" "leg_l_ik_footroll_ikh.pvy";
connectAttr "leg_l_ik_footroll_ikh_pvcns.ctz" "leg_l_ik_footroll_ikh.pvz";
connectAttr "leg_l_ik_footroll_ikh.pim" "leg_l_ik_footroll_ikh_pvcns.cpim";
connectAttr "leg_01_l_ik_footroll_jnt.pm" "leg_l_ik_footroll_ikh_pvcns.ps";
connectAttr "leg_01_l_ik_footroll_jnt.t" "leg_l_ik_footroll_ikh_pvcns.crp";
connectAttr "leg_l_pv_ik_ctrl.t" "leg_l_ik_footroll_ikh_pvcns.tg[0].tt";
connectAttr "leg_l_pv_ik_ctrl.rp" "leg_l_ik_footroll_ikh_pvcns.tg[0].trp";
connectAttr "leg_l_pv_ik_ctrl.rpt" "leg_l_ik_footroll_ikh_pvcns.tg[0].trt";
connectAttr "leg_l_pv_ik_ctrl.pm" "leg_l_ik_footroll_ikh_pvcns.tg[0].tpm";
connectAttr "leg_l_ik_footroll_ikh_pvcns.w0" "leg_l_ik_footroll_ikh_pvcns.tg[0].tw"
		;
connectAttr "pelvis_cnst_dmm5.ot" "leg_01_l_ik_footroll_jnt.t";
connectAttr "pelvis_cnst_dmm5.os" "leg_01_l_ik_footroll_jnt.s";
connectAttr "pelvis_jo_cnst_dmm3.or" "leg_01_l_ik_footroll_jnt.r";
connectAttr "leg_03_l_ik_footroll_jnt.tx" "leg_l_ik_footroll_eff.tx";
connectAttr "leg_03_l_ik_footroll_jnt.ty" "leg_l_ik_footroll_eff.ty";
connectAttr "leg_03_l_ik_footroll_jnt.tz" "leg_l_ik_footroll_eff.tz";
connectAttr "leg_03_l_ik_footroll_jnt.opm" "leg_l_ik_footroll_eff.opm";
connectAttr "leg_l_module.fk" "leg_l_fk.v";
connectAttr "pelvis_cnst_dmm3.os" "upperleg_l_fk_ctrl_zero.s";
connectAttr "pelvis_cnst_dmm3.or" "upperleg_l_fk_ctrl_zero.r";
connectAttr "pelvis_cnst_dmm3.ot" "upperleg_l_fk_ctrl_zero.t";
connectAttr "upperleg_l_fk_ctrl_space_translate_dmm.ot" "upperleg_l_fk_ctrl_spc.t"
		;
connectAttr "upperleg_l_fk_ctrl_space_rotate_dmm.or" "upperleg_l_fk_ctrl_spc.r";
connectAttr "body_cnst_dmm2.or" "upperleg_l_fk_ctrl_body_space.r";
connectAttr "body_cnst_dmm2.ot" "upperleg_l_fk_ctrl_body_space.t";
connectAttr "main_cnst_dmm2.or" "upperleg_l_fk_ctrl_global_space.r";
connectAttr "main_cnst_dmm2.ot" "upperleg_l_fk_ctrl_global_space.t";
connectAttr "leg_l_module.ikfk" "leg_l_ikfk.v";
connectAttr "upperleg_l_fk_cnst_dmm.os" "leg_01_l_fk_srt.s";
connectAttr "upperleg_l_fk_cnst_dmm.or" "leg_01_l_fk_srt.r";
connectAttr "upperleg_l_fk_cnst_dmm.ot" "leg_01_l_fk_srt.t";
connectAttr "lowerleg_l_fk_cnst_dmm.os" "leg_02_l_fk_srt.s";
connectAttr "lowerleg_l_fk_cnst_dmm.or" "leg_02_l_fk_srt.r";
connectAttr "lowerleg_l_fk_cnst_dmm.ot" "leg_02_l_fk_srt.t";
connectAttr "ankle_l_fk_cnst_dmm.os" "leg_03_l_fk_srt.s";
connectAttr "ankle_l_fk_cnst_dmm.or" "leg_03_l_fk_srt.r";
connectAttr "ankle_l_fk_cnst_dmm.ot" "leg_03_l_fk_srt.t";
connectAttr "leg_01_l_ik_cnst_dmm.os" "leg_01_l_ik_srt.s";
connectAttr "leg_01_l_ik_cnst_dmm.or" "leg_01_l_ik_srt.r";
connectAttr "leg_01_l_ik_cnst_dmm.ot" "leg_01_l_ik_srt.t";
connectAttr "leg_02_l_ik_cnst_dmm.os" "leg_02_l_ik_srt.s";
connectAttr "leg_02_l_ik_cnst_dmm.or" "leg_02_l_ik_srt.r";
connectAttr "leg_02_l_ik_cnst_dmm.ot" "leg_02_l_ik_srt.t";
connectAttr "leg_03_l_ik_cnst_dmm.os" "leg_03_l_ik_srt.s";
connectAttr "leg_03_l_ik_cnst_dmm.or" "leg_03_l_ik_srt.r";
connectAttr "leg_03_l_ik_cnst_dmm.ot" "leg_03_l_ik_srt.t";
connectAttr "leg_01_l_ikfk_dmm.osx" "leg_01_l_ikfk_srt.sx";
connectAttr "leg_01_l_ikfk_dmm.osy" "leg_01_l_ikfk_srt.sy";
connectAttr "leg_01_l_ikfk_dmm.osz" "leg_01_l_ikfk_srt.sz";
connectAttr "leg_01_l_ikfk_dmm.orx" "leg_01_l_ikfk_srt.rx";
connectAttr "leg_01_l_ikfk_dmm.ory" "leg_01_l_ikfk_srt.ry";
connectAttr "leg_01_l_ikfk_dmm.orz" "leg_01_l_ikfk_srt.rz";
connectAttr "leg_01_l_ikfk_dmm.otx" "leg_01_l_ikfk_srt.tx";
connectAttr "leg_01_l_ikfk_dmm.oty" "leg_01_l_ikfk_srt.ty";
connectAttr "leg_01_l_ikfk_dmm.otz" "leg_01_l_ikfk_srt.tz";
connectAttr "leg_02_l_ikfk_dmm.osx" "leg_02_l_ikfk_srt.sx";
connectAttr "leg_02_l_ikfk_dmm.osy" "leg_02_l_ikfk_srt.sy";
connectAttr "leg_02_l_ikfk_dmm.osz" "leg_02_l_ikfk_srt.sz";
connectAttr "leg_02_l_ikfk_dmm.orx" "leg_02_l_ikfk_srt.rx";
connectAttr "leg_02_l_ikfk_dmm.ory" "leg_02_l_ikfk_srt.ry";
connectAttr "leg_02_l_ikfk_dmm.orz" "leg_02_l_ikfk_srt.rz";
connectAttr "leg_02_l_ikfk_dmm.otx" "leg_02_l_ikfk_srt.tx";
connectAttr "leg_02_l_ikfk_dmm.oty" "leg_02_l_ikfk_srt.ty";
connectAttr "leg_02_l_ikfk_dmm.otz" "leg_02_l_ikfk_srt.tz";
connectAttr "leg_03_l_ikfk_dmm.osx" "leg_03_l_ikfk_srt.sx";
connectAttr "leg_03_l_ikfk_dmm.osy" "leg_03_l_ikfk_srt.sy";
connectAttr "leg_03_l_ikfk_dmm.osz" "leg_03_l_ikfk_srt.sz";
connectAttr "leg_03_l_ikfk_dmm.orx" "leg_03_l_ikfk_srt.rx";
connectAttr "leg_03_l_ikfk_dmm.ory" "leg_03_l_ikfk_srt.ry";
connectAttr "leg_03_l_ikfk_dmm.orz" "leg_03_l_ikfk_srt.rz";
connectAttr "leg_03_l_ikfk_dmm.otx" "leg_03_l_ikfk_srt.tx";
connectAttr "leg_03_l_ikfk_dmm.oty" "leg_03_l_ikfk_srt.ty";
connectAttr "leg_03_l_ikfk_dmm.otz" "leg_03_l_ikfk_srt.tz";
connectAttr "leg_l_module.extra" "leg_l_extra.v";
connectAttr "clavicle_r_module.ik" "clavicle_r_ik.v";
connectAttr "clavicle_r_module.fk" "clavicle_r_fk.v";
connectAttr "spine_03_cnst_dmm.os" "clavicle_r_ctrl_zero.s";
connectAttr "spine_03_cnst_dmm.or" "clavicle_r_ctrl_zero.r";
connectAttr "spine_03_cnst_dmm.ot" "clavicle_r_ctrl_zero.t";
connectAttr "clavicle_r_module.ikfk" "clavicle_r_ikfk.v";
connectAttr "clavicle_r_module.extra" "clavicle_r_extra.v";
connectAttr "clavicle_l_module.ik" "clavicle_l_ik.v";
connectAttr "clavicle_l_module.fk" "clavicle_l_fk.v";
connectAttr "spine_03_cnst_dmm1.os" "clavicle_l_ctrl_zero.s";
connectAttr "spine_03_cnst_dmm1.or" "clavicle_l_ctrl_zero.r";
connectAttr "spine_03_cnst_dmm1.ot" "clavicle_l_ctrl_zero.t";
connectAttr "clavicle_l_module.ikfk" "clavicle_l_ikfk.v";
connectAttr "clavicle_l_module.extra" "clavicle_l_extra.v";
connectAttr "global_ctrl.r_arm" "arm_r_module.ik";
connectAttr "global_ctrl.r_armReversed" "arm_r_module.fk";
connectAttr "arm_r_module.ik" "arm_r_ik.v";
connectAttr "hand_01_r_ik_cnst_dmm.os" "wrist_r_ik_srt_zero.s";
connectAttr "hand_01_r_ik_cnst_dmm.or" "wrist_r_ik_srt_zero.r";
connectAttr "hand_01_r_ik_cnst_dmm.ot" "wrist_r_ik_srt_zero.t";
connectAttr "arm_01_r_ik_jnt.msg" "arm_r_ik_ikh.hsj";
connectAttr "arm_r_ik_eff.hp" "arm_r_ik_ikh.hee";
connectAttr "ikRPsolver.msg" "arm_r_ik_ikh.hsv";
connectAttr "arm_r_ik_ikh_pvcns.ctx" "arm_r_ik_ikh.pvx";
connectAttr "arm_r_ik_ikh_pvcns.cty" "arm_r_ik_ikh.pvy";
connectAttr "arm_r_ik_ikh_pvcns.ctz" "arm_r_ik_ikh.pvz";
connectAttr "arm_r_ik_ikh.pim" "arm_r_ik_ikh_pvcns.cpim";
connectAttr "arm_01_r_ik_jnt.pm" "arm_r_ik_ikh_pvcns.ps";
connectAttr "arm_01_r_ik_jnt.t" "arm_r_ik_ikh_pvcns.crp";
connectAttr "arm_r_pv_ik_ctrl.t" "arm_r_ik_ikh_pvcns.tg[0].tt";
connectAttr "arm_r_pv_ik_ctrl.rp" "arm_r_ik_ikh_pvcns.tg[0].trp";
connectAttr "arm_r_pv_ik_ctrl.rpt" "arm_r_ik_ikh_pvcns.tg[0].trt";
connectAttr "arm_r_pv_ik_ctrl.pm" "arm_r_ik_ikh_pvcns.tg[0].tpm";
connectAttr "arm_r_ik_ikh_pvcns.w0" "arm_r_ik_ikh_pvcns.tg[0].tw";
connectAttr "arm_r_pv_ik_ctrl_zero_cns.ctx" "arm_r_pv_ik_ctrl_zero.tx";
connectAttr "arm_r_pv_ik_ctrl_zero_cns.cty" "arm_r_pv_ik_ctrl_zero.ty";
connectAttr "arm_r_pv_ik_ctrl_zero_cns.ctz" "arm_r_pv_ik_ctrl_zero.tz";
connectAttr "arm_r_pv_ik_ctrl_zero_cns.crx" "arm_r_pv_ik_ctrl_zero.rx";
connectAttr "arm_r_pv_ik_ctrl_zero_cns.cry" "arm_r_pv_ik_ctrl_zero.ry";
connectAttr "arm_r_pv_ik_ctrl_zero_cns.crz" "arm_r_pv_ik_ctrl_zero.rz";
connectAttr "arm_r_pv_ik_ctrl_zero_scns.csx" "arm_r_pv_ik_ctrl_zero.sx";
connectAttr "arm_r_pv_ik_ctrl_zero_scns.csy" "arm_r_pv_ik_ctrl_zero.sy";
connectAttr "arm_r_pv_ik_ctrl_zero_scns.csz" "arm_r_pv_ik_ctrl_zero.sz";
connectAttr "arm_r_pv_ik_ctrl_space_dmm.ot" "arm_r_pv_ik_ctrl_spc.t";
connectAttr "arm_r_pv_ik_ctrl_space_dmm.or" "arm_r_pv_ik_ctrl_spc.r";
connectAttr "clavicle_r_cnst_dmm2.or" "arm_r_pv_ik_ctrl_clavicle_space.r";
connectAttr "clavicle_r_cnst_dmm2.ot" "arm_r_pv_ik_ctrl_clavicle_space.t";
connectAttr "body_cnst_dmm5.or" "arm_r_pv_ik_ctrl_body_space.r";
connectAttr "body_cnst_dmm5.ot" "arm_r_pv_ik_ctrl_body_space.t";
connectAttr "main_cnst_dmm5.or" "arm_r_pv_ik_ctrl_global_space.r";
connectAttr "main_cnst_dmm5.ot" "arm_r_pv_ik_ctrl_global_space.t";
connectAttr "hand_01_r_ik_cnst_dmm1.or" "arm_r_pv_ik_ctrl_hand_space.r";
connectAttr "hand_01_r_ik_cnst_dmm1.ot" "arm_r_pv_ik_ctrl_hand_space.t";
connectAttr "arm_r_pv_ik_ctrl_zero.ro" "arm_r_pv_ik_ctrl_zero_cns.cro";
connectAttr "arm_r_pv_ik_ctrl_zero.pim" "arm_r_pv_ik_ctrl_zero_cns.cpim";
connectAttr "arm_r_pv_ik_ctrl_zero.rp" "arm_r_pv_ik_ctrl_zero_cns.crp";
connectAttr "arm_r_pv_ik_ctrl_zero.rpt" "arm_r_pv_ik_ctrl_zero_cns.crt";
connectAttr "main_space.t" "arm_r_pv_ik_ctrl_zero_cns.tg[0].tt";
connectAttr "main_space.rp" "arm_r_pv_ik_ctrl_zero_cns.tg[0].trp";
connectAttr "main_space.rpt" "arm_r_pv_ik_ctrl_zero_cns.tg[0].trt";
connectAttr "main_space.r" "arm_r_pv_ik_ctrl_zero_cns.tg[0].tr";
connectAttr "main_space.ro" "arm_r_pv_ik_ctrl_zero_cns.tg[0].tro";
connectAttr "main_space.s" "arm_r_pv_ik_ctrl_zero_cns.tg[0].ts";
connectAttr "main_space.pm" "arm_r_pv_ik_ctrl_zero_cns.tg[0].tpm";
connectAttr "arm_r_pv_ik_ctrl_zero_cns.w0" "arm_r_pv_ik_ctrl_zero_cns.tg[0].tw";
connectAttr "arm_r_pv_ik_ctrl_zero.pim" "arm_r_pv_ik_ctrl_zero_scns.cpim";
connectAttr "main_space.s" "arm_r_pv_ik_ctrl_zero_scns.tg[0].ts";
connectAttr "main_space.pm" "arm_r_pv_ik_ctrl_zero_scns.tg[0].tpm";
connectAttr "arm_r_pv_ik_ctrl_zero_scns.w0" "arm_r_pv_ik_ctrl_zero_scns.tg[0].tw"
		;
connectAttr "clavicle_r_cnst_dmm3.ot" "arm_01_r_ik_jnt.t";
connectAttr "clavicle_r_cnst_dmm3.os" "arm_01_r_ik_jnt.s";
connectAttr "clavicle_r_jo_cnst_dmm.or" "arm_01_r_ik_jnt.r";
connectAttr "arm_02_r_ik_stretch_translate_mdv.o" "arm_02_r_ik_jnt.t";
connectAttr "arm_03_r_ik_stretch_translate_mdv.o" "arm_03_r_ik_jnt.t";
connectAttr "arm_03_r_ik_jnt.tx" "arm_r_ik_eff.tx";
connectAttr "arm_03_r_ik_jnt.ty" "arm_r_ik_eff.ty";
connectAttr "arm_03_r_ik_jnt.tz" "arm_r_ik_eff.tz";
connectAttr "arm_03_r_ik_jnt.opm" "arm_r_ik_eff.opm";
connectAttr "arm_01_r_ik_jnt.t" "arm_01_r_ik_stretch_srt.t";
connectAttr "arm_01_r_ik_jnt.s" "arm_01_r_ik_stretch_srt.s";
connectAttr "arm_r_module.fk" "arm_r_fk.v";
connectAttr "clavicle_r_cnst_dmm1.os" "upperarm_r_fk_ctrl_zero.s";
connectAttr "clavicle_r_cnst_dmm1.or" "upperarm_r_fk_ctrl_zero.r";
connectAttr "clavicle_r_cnst_dmm1.ot" "upperarm_r_fk_ctrl_zero.t";
connectAttr "upperarm_r_fk_ctrl_space_translate_dmm.ot" "upperarm_r_fk_ctrl_spc.t"
		;
connectAttr "upperarm_r_fk_ctrl_space_rotate_dmm.or" "upperarm_r_fk_ctrl_spc.r";
connectAttr "lowerarm_r_fk_ctrl_fk_length_mdv.o" "lowerarm_r_fk_ctrl_zero.t";
connectAttr "wrist_r_fk_srt_fk_length_mdv.o" "wrist_r_fk_srt_zero.t";
connectAttr "clavicle_r_cnst_dmm.or" "upperarm_r_fk_ctrl_clavicle_space.r";
connectAttr "clavicle_r_cnst_dmm.ot" "upperarm_r_fk_ctrl_clavicle_space.t";
connectAttr "body_cnst_dmm4.or" "upperarm_r_fk_ctrl_body_space.r";
connectAttr "body_cnst_dmm4.ot" "upperarm_r_fk_ctrl_body_space.t";
connectAttr "main_cnst_dmm4.or" "upperarm_r_fk_ctrl_global_space.r";
connectAttr "main_cnst_dmm4.ot" "upperarm_r_fk_ctrl_global_space.t";
connectAttr "arm_r_module.ikfk" "arm_r_ikfk.v";
connectAttr "upperarm_r_fk_cnst_dmm.os" "arm_01_r_fk_srt.s";
connectAttr "upperarm_r_fk_cnst_dmm.or" "arm_01_r_fk_srt.r";
connectAttr "upperarm_r_fk_cnst_dmm.ot" "arm_01_r_fk_srt.t";
connectAttr "lowerarm_r_fk_cnst_dmm.os" "arm_02_r_fk_srt.s";
connectAttr "lowerarm_r_fk_cnst_dmm.or" "arm_02_r_fk_srt.r";
connectAttr "lowerarm_r_fk_cnst_dmm.ot" "arm_02_r_fk_srt.t";
connectAttr "wrist_r_fk_cnst_dmm.os" "arm_03_r_fk_srt.s";
connectAttr "wrist_r_fk_cnst_dmm.or" "arm_03_r_fk_srt.r";
connectAttr "wrist_r_fk_cnst_dmm.ot" "arm_03_r_fk_srt.t";
connectAttr "arm_01_r_ik_cnst_dmm.os" "arm_01_r_ik_srt.s";
connectAttr "arm_01_r_ik_cnst_dmm.or" "arm_01_r_ik_srt.r";
connectAttr "arm_01_r_ik_cnst_dmm.ot" "arm_01_r_ik_srt.t";
connectAttr "arm_02_r_ik_cnst_dmm.os" "arm_02_r_ik_srt.s";
connectAttr "arm_02_r_ik_cnst_dmm.or" "arm_02_r_ik_srt.r";
connectAttr "arm_02_r_ik_cnst_dmm.ot" "arm_02_r_ik_srt.t";
connectAttr "arm_03_r_ik_cnst_dmm.os" "arm_03_r_ik_srt.s";
connectAttr "arm_03_r_ik_cnst_dmm.or" "arm_03_r_ik_srt.r";
connectAttr "arm_03_r_ik_cnst_dmm.ot" "arm_03_r_ik_srt.t";
connectAttr "arm_01_r_ikfk_dmm.osx" "arm_01_r_ikfk_srt.sx";
connectAttr "arm_01_r_ikfk_dmm.osy" "arm_01_r_ikfk_srt.sy";
connectAttr "arm_01_r_ikfk_dmm.osz" "arm_01_r_ikfk_srt.sz";
connectAttr "arm_01_r_ikfk_dmm.orx" "arm_01_r_ikfk_srt.rx";
connectAttr "arm_01_r_ikfk_dmm.ory" "arm_01_r_ikfk_srt.ry";
connectAttr "arm_01_r_ikfk_dmm.orz" "arm_01_r_ikfk_srt.rz";
connectAttr "arm_01_r_ikfk_dmm.otx" "arm_01_r_ikfk_srt.tx";
connectAttr "arm_01_r_ikfk_dmm.oty" "arm_01_r_ikfk_srt.ty";
connectAttr "arm_01_r_ikfk_dmm.otz" "arm_01_r_ikfk_srt.tz";
connectAttr "arm_02_r_ikfk_dmm.osx" "arm_02_r_ikfk_srt.sx";
connectAttr "arm_02_r_ikfk_dmm.osy" "arm_02_r_ikfk_srt.sy";
connectAttr "arm_02_r_ikfk_dmm.osz" "arm_02_r_ikfk_srt.sz";
connectAttr "arm_02_r_ikfk_dmm.orx" "arm_02_r_ikfk_srt.rx";
connectAttr "arm_02_r_ikfk_dmm.ory" "arm_02_r_ikfk_srt.ry";
connectAttr "arm_02_r_ikfk_dmm.orz" "arm_02_r_ikfk_srt.rz";
connectAttr "arm_02_r_ikfk_dmm.otx" "arm_02_r_ikfk_srt.tx";
connectAttr "arm_02_r_ikfk_dmm.oty" "arm_02_r_ikfk_srt.ty";
connectAttr "arm_02_r_ikfk_dmm.otz" "arm_02_r_ikfk_srt.tz";
connectAttr "arm_03_r_ikfk_dmm.osx" "arm_03_r_ikfk_srt.sx";
connectAttr "arm_03_r_ikfk_dmm.osy" "arm_03_r_ikfk_srt.sy";
connectAttr "arm_03_r_ikfk_dmm.osz" "arm_03_r_ikfk_srt.sz";
connectAttr "arm_03_r_ikfk_dmm.orx" "arm_03_r_ikfk_srt.rx";
connectAttr "arm_03_r_ikfk_dmm.ory" "arm_03_r_ikfk_srt.ry";
connectAttr "arm_03_r_ikfk_dmm.orz" "arm_03_r_ikfk_srt.rz";
connectAttr "arm_03_r_ikfk_dmm.otx" "arm_03_r_ikfk_srt.tx";
connectAttr "arm_03_r_ikfk_dmm.oty" "arm_03_r_ikfk_srt.ty";
connectAttr "arm_03_r_ikfk_dmm.otz" "arm_03_r_ikfk_srt.tz";
connectAttr "arm_r_module.extra" "arm_r_extra.v";
connectAttr "global_ctrl.l_arm" "arm_l_module.ik";
connectAttr "global_ctrl.l_armReversed" "arm_l_module.fk";
connectAttr "arm_l_module.ik" "arm_l_ik.v";
connectAttr "hand_01_l_ik_cnst_dmm.os" "wrist_l_ik_srt_zero.s";
connectAttr "hand_01_l_ik_cnst_dmm.or" "wrist_l_ik_srt_zero.r";
connectAttr "hand_01_l_ik_cnst_dmm.ot" "wrist_l_ik_srt_zero.t";
connectAttr "arm_01_l_ik_jnt.msg" "arm_l_ik_ikh.hsj";
connectAttr "arm_l_ik_eff.hp" "arm_l_ik_ikh.hee";
connectAttr "ikRPsolver.msg" "arm_l_ik_ikh.hsv";
connectAttr "arm_l_ik_ikh_pvcns.ctx" "arm_l_ik_ikh.pvx";
connectAttr "arm_l_ik_ikh_pvcns.cty" "arm_l_ik_ikh.pvy";
connectAttr "arm_l_ik_ikh_pvcns.ctz" "arm_l_ik_ikh.pvz";
connectAttr "arm_l_ik_ikh.pim" "arm_l_ik_ikh_pvcns.cpim";
connectAttr "arm_01_l_ik_jnt.pm" "arm_l_ik_ikh_pvcns.ps";
connectAttr "arm_01_l_ik_jnt.t" "arm_l_ik_ikh_pvcns.crp";
connectAttr "arm_l_pv_ik_ctrl.t" "arm_l_ik_ikh_pvcns.tg[0].tt";
connectAttr "arm_l_pv_ik_ctrl.rp" "arm_l_ik_ikh_pvcns.tg[0].trp";
connectAttr "arm_l_pv_ik_ctrl.rpt" "arm_l_ik_ikh_pvcns.tg[0].trt";
connectAttr "arm_l_pv_ik_ctrl.pm" "arm_l_ik_ikh_pvcns.tg[0].tpm";
connectAttr "arm_l_ik_ikh_pvcns.w0" "arm_l_ik_ikh_pvcns.tg[0].tw";
connectAttr "arm_l_pv_ik_ctrl_zero_cns.ctx" "arm_l_pv_ik_ctrl_zero.tx";
connectAttr "arm_l_pv_ik_ctrl_zero_cns.cty" "arm_l_pv_ik_ctrl_zero.ty";
connectAttr "arm_l_pv_ik_ctrl_zero_cns.ctz" "arm_l_pv_ik_ctrl_zero.tz";
connectAttr "arm_l_pv_ik_ctrl_zero_cns.crx" "arm_l_pv_ik_ctrl_zero.rx";
connectAttr "arm_l_pv_ik_ctrl_zero_cns.cry" "arm_l_pv_ik_ctrl_zero.ry";
connectAttr "arm_l_pv_ik_ctrl_zero_cns.crz" "arm_l_pv_ik_ctrl_zero.rz";
connectAttr "arm_l_pv_ik_ctrl_zero_scns.csx" "arm_l_pv_ik_ctrl_zero.sx";
connectAttr "arm_l_pv_ik_ctrl_zero_scns.csy" "arm_l_pv_ik_ctrl_zero.sy";
connectAttr "arm_l_pv_ik_ctrl_zero_scns.csz" "arm_l_pv_ik_ctrl_zero.sz";
connectAttr "arm_l_pv_ik_ctrl_space_dmm.ot" "arm_l_pv_ik_ctrl_spc.t";
connectAttr "arm_l_pv_ik_ctrl_space_dmm.or" "arm_l_pv_ik_ctrl_spc.r";
connectAttr "clavicle_l_cnst_dmm2.or" "arm_l_pv_ik_ctrl_clavicle_space.r";
connectAttr "clavicle_l_cnst_dmm2.ot" "arm_l_pv_ik_ctrl_clavicle_space.t";
connectAttr "body_cnst_dmm7.or" "arm_l_pv_ik_ctrl_body_space.r";
connectAttr "body_cnst_dmm7.ot" "arm_l_pv_ik_ctrl_body_space.t";
connectAttr "main_cnst_dmm7.or" "arm_l_pv_ik_ctrl_global_space.r";
connectAttr "main_cnst_dmm7.ot" "arm_l_pv_ik_ctrl_global_space.t";
connectAttr "hand_01_l_ik_cnst_dmm1.or" "arm_l_pv_ik_ctrl_hand_space.r";
connectAttr "hand_01_l_ik_cnst_dmm1.ot" "arm_l_pv_ik_ctrl_hand_space.t";
connectAttr "arm_l_pv_ik_ctrl_zero.ro" "arm_l_pv_ik_ctrl_zero_cns.cro";
connectAttr "arm_l_pv_ik_ctrl_zero.pim" "arm_l_pv_ik_ctrl_zero_cns.cpim";
connectAttr "arm_l_pv_ik_ctrl_zero.rp" "arm_l_pv_ik_ctrl_zero_cns.crp";
connectAttr "arm_l_pv_ik_ctrl_zero.rpt" "arm_l_pv_ik_ctrl_zero_cns.crt";
connectAttr "main_space.t" "arm_l_pv_ik_ctrl_zero_cns.tg[0].tt";
connectAttr "main_space.rp" "arm_l_pv_ik_ctrl_zero_cns.tg[0].trp";
connectAttr "main_space.rpt" "arm_l_pv_ik_ctrl_zero_cns.tg[0].trt";
connectAttr "main_space.r" "arm_l_pv_ik_ctrl_zero_cns.tg[0].tr";
connectAttr "main_space.ro" "arm_l_pv_ik_ctrl_zero_cns.tg[0].tro";
connectAttr "main_space.s" "arm_l_pv_ik_ctrl_zero_cns.tg[0].ts";
connectAttr "main_space.pm" "arm_l_pv_ik_ctrl_zero_cns.tg[0].tpm";
connectAttr "arm_l_pv_ik_ctrl_zero_cns.w0" "arm_l_pv_ik_ctrl_zero_cns.tg[0].tw";
connectAttr "arm_l_pv_ik_ctrl_zero.pim" "arm_l_pv_ik_ctrl_zero_scns.cpim";
connectAttr "main_space.s" "arm_l_pv_ik_ctrl_zero_scns.tg[0].ts";
connectAttr "main_space.pm" "arm_l_pv_ik_ctrl_zero_scns.tg[0].tpm";
connectAttr "arm_l_pv_ik_ctrl_zero_scns.w0" "arm_l_pv_ik_ctrl_zero_scns.tg[0].tw"
		;
connectAttr "clavicle_l_cnst_dmm3.ot" "arm_01_l_ik_jnt.t";
connectAttr "clavicle_l_cnst_dmm3.os" "arm_01_l_ik_jnt.s";
connectAttr "clavicle_l_jo_cnst_dmm.or" "arm_01_l_ik_jnt.r";
connectAttr "arm_02_l_ik_stretch_translate_mdv.o" "arm_02_l_ik_jnt.t";
connectAttr "arm_03_l_ik_stretch_translate_mdv.o" "arm_03_l_ik_jnt.t";
connectAttr "arm_03_l_ik_jnt.tx" "arm_l_ik_eff.tx";
connectAttr "arm_03_l_ik_jnt.ty" "arm_l_ik_eff.ty";
connectAttr "arm_03_l_ik_jnt.tz" "arm_l_ik_eff.tz";
connectAttr "arm_03_l_ik_jnt.opm" "arm_l_ik_eff.opm";
connectAttr "arm_01_l_ik_jnt.t" "arm_01_l_ik_stretch_srt.t";
connectAttr "arm_01_l_ik_jnt.s" "arm_01_l_ik_stretch_srt.s";
connectAttr "arm_l_module.fk" "arm_l_fk.v";
connectAttr "clavicle_l_cnst_dmm1.os" "upperarm_l_fk_ctrl_zero.s";
connectAttr "clavicle_l_cnst_dmm1.or" "upperarm_l_fk_ctrl_zero.r";
connectAttr "clavicle_l_cnst_dmm1.ot" "upperarm_l_fk_ctrl_zero.t";
connectAttr "upperarm_l_fk_ctrl_space_translate_dmm.ot" "upperarm_l_fk_ctrl_spc.t"
		;
connectAttr "upperarm_l_fk_ctrl_space_rotate_dmm.or" "upperarm_l_fk_ctrl_spc.r";
connectAttr "lowerarm_l_fk_ctrl_fk_length_mdv.o" "lowerarm_l_fk_ctrl_zero.t";
connectAttr "wrist_l_fk_srt_fk_length_mdv.o" "wrist_l_fk_srt_zero.t";
connectAttr "clavicle_l_cnst_dmm.or" "upperarm_l_fk_ctrl_clavicle_space.r";
connectAttr "clavicle_l_cnst_dmm.ot" "upperarm_l_fk_ctrl_clavicle_space.t";
connectAttr "body_cnst_dmm6.or" "upperarm_l_fk_ctrl_body_space.r";
connectAttr "body_cnst_dmm6.ot" "upperarm_l_fk_ctrl_body_space.t";
connectAttr "main_cnst_dmm6.or" "upperarm_l_fk_ctrl_global_space.r";
connectAttr "main_cnst_dmm6.ot" "upperarm_l_fk_ctrl_global_space.t";
connectAttr "arm_l_module.ikfk" "arm_l_ikfk.v";
connectAttr "upperarm_l_fk_cnst_dmm.os" "arm_01_l_fk_srt.s";
connectAttr "upperarm_l_fk_cnst_dmm.or" "arm_01_l_fk_srt.r";
connectAttr "upperarm_l_fk_cnst_dmm.ot" "arm_01_l_fk_srt.t";
connectAttr "lowerarm_l_fk_cnst_dmm.os" "arm_02_l_fk_srt.s";
connectAttr "lowerarm_l_fk_cnst_dmm.or" "arm_02_l_fk_srt.r";
connectAttr "lowerarm_l_fk_cnst_dmm.ot" "arm_02_l_fk_srt.t";
connectAttr "wrist_l_fk_cnst_dmm.os" "arm_03_l_fk_srt.s";
connectAttr "wrist_l_fk_cnst_dmm.or" "arm_03_l_fk_srt.r";
connectAttr "wrist_l_fk_cnst_dmm.ot" "arm_03_l_fk_srt.t";
connectAttr "arm_01_l_ik_cnst_dmm.os" "arm_01_l_ik_srt.s";
connectAttr "arm_01_l_ik_cnst_dmm.or" "arm_01_l_ik_srt.r";
connectAttr "arm_01_l_ik_cnst_dmm.ot" "arm_01_l_ik_srt.t";
connectAttr "arm_02_l_ik_cnst_dmm.os" "arm_02_l_ik_srt.s";
connectAttr "arm_02_l_ik_cnst_dmm.or" "arm_02_l_ik_srt.r";
connectAttr "arm_02_l_ik_cnst_dmm.ot" "arm_02_l_ik_srt.t";
connectAttr "arm_03_l_ik_cnst_dmm.os" "arm_03_l_ik_srt.s";
connectAttr "arm_03_l_ik_cnst_dmm.or" "arm_03_l_ik_srt.r";
connectAttr "arm_03_l_ik_cnst_dmm.ot" "arm_03_l_ik_srt.t";
connectAttr "arm_01_l_ikfk_dmm.osx" "arm_01_l_ikfk_srt.sx";
connectAttr "arm_01_l_ikfk_dmm.osy" "arm_01_l_ikfk_srt.sy";
connectAttr "arm_01_l_ikfk_dmm.osz" "arm_01_l_ikfk_srt.sz";
connectAttr "arm_01_l_ikfk_dmm.orx" "arm_01_l_ikfk_srt.rx";
connectAttr "arm_01_l_ikfk_dmm.ory" "arm_01_l_ikfk_srt.ry";
connectAttr "arm_01_l_ikfk_dmm.orz" "arm_01_l_ikfk_srt.rz";
connectAttr "arm_01_l_ikfk_dmm.otx" "arm_01_l_ikfk_srt.tx";
connectAttr "arm_01_l_ikfk_dmm.oty" "arm_01_l_ikfk_srt.ty";
connectAttr "arm_01_l_ikfk_dmm.otz" "arm_01_l_ikfk_srt.tz";
connectAttr "arm_02_l_ikfk_dmm.osx" "arm_02_l_ikfk_srt.sx";
connectAttr "arm_02_l_ikfk_dmm.osy" "arm_02_l_ikfk_srt.sy";
connectAttr "arm_02_l_ikfk_dmm.osz" "arm_02_l_ikfk_srt.sz";
connectAttr "arm_02_l_ikfk_dmm.orx" "arm_02_l_ikfk_srt.rx";
connectAttr "arm_02_l_ikfk_dmm.ory" "arm_02_l_ikfk_srt.ry";
connectAttr "arm_02_l_ikfk_dmm.orz" "arm_02_l_ikfk_srt.rz";
connectAttr "arm_02_l_ikfk_dmm.otx" "arm_02_l_ikfk_srt.tx";
connectAttr "arm_02_l_ikfk_dmm.oty" "arm_02_l_ikfk_srt.ty";
connectAttr "arm_02_l_ikfk_dmm.otz" "arm_02_l_ikfk_srt.tz";
connectAttr "arm_03_l_ikfk_dmm.osx" "arm_03_l_ikfk_srt.sx";
connectAttr "arm_03_l_ikfk_dmm.osy" "arm_03_l_ikfk_srt.sy";
connectAttr "arm_03_l_ikfk_dmm.osz" "arm_03_l_ikfk_srt.sz";
connectAttr "arm_03_l_ikfk_dmm.orx" "arm_03_l_ikfk_srt.rx";
connectAttr "arm_03_l_ikfk_dmm.ory" "arm_03_l_ikfk_srt.ry";
connectAttr "arm_03_l_ikfk_dmm.orz" "arm_03_l_ikfk_srt.rz";
connectAttr "arm_03_l_ikfk_dmm.otx" "arm_03_l_ikfk_srt.tx";
connectAttr "arm_03_l_ikfk_dmm.oty" "arm_03_l_ikfk_srt.ty";
connectAttr "arm_03_l_ikfk_dmm.otz" "arm_03_l_ikfk_srt.tz";
connectAttr "arm_l_module.extra" "arm_l_extra.v";
connectAttr "l_arm_rev.ox" "global_ctrl.l_armReversed";
connectAttr "r_arm_rev.ox" "global_ctrl.r_armReversed";
connectAttr "l_leg_rev.ox" "global_ctrl.l_legReversed";
connectAttr "r_leg_rev.ox" "global_ctrl.r_legReversed";
connectAttr "clavicle_l_clavicle_guideShape.wp" "curveShape1.cp[0]";
connectAttr "clavicle_l_clavicle_end_guideShape.wp" "curveShape1.cp[1]";
connectAttr "arm_l_bone01_guideShape.wp" "curveShape2.cp[0]";
connectAttr "arm_l_bone02_guideShape.wp" "curveShape2.cp[1]";
connectAttr "arm_l_bone02_guideShape.wp" "curveShape3.cp[0]";
connectAttr "arm_l_bone03_guideShape.wp" "curveShape3.cp[1]";
connectAttr "leg_l_bone01_guideShape.wp" "curveShape4.cp[0]";
connectAttr "leg_l_bone02_guideShape.wp" "curveShape4.cp[1]";
connectAttr "leg_l_bone02_guideShape.wp" "curveShape5.cp[0]";
connectAttr "leg_l_bone03_guideShape.wp" "curveShape5.cp[1]";
connectAttr "clavicle_r_clavicle_guideShape.wp" "curveShape6.cp[0]";
connectAttr "clavicle_r_clavicle_end_guideShape.wp" "curveShape6.cp[1]";
connectAttr "arm_r_bone01_guideShape.wp" "curveShape7.cp[0]";
connectAttr "arm_r_bone02_guideShape.wp" "curveShape7.cp[1]";
connectAttr "arm_r_bone02_guideShape.wp" "curveShape8.cp[0]";
connectAttr "arm_r_bone03_guideShape.wp" "curveShape8.cp[1]";
connectAttr "leg_r_bone01_guideShape.wp" "curveShape9.cp[0]";
connectAttr "leg_r_bone02_guideShape.wp" "curveShape9.cp[1]";
connectAttr "leg_r_bone02_guideShape.wp" "curveShape10.cp[0]";
connectAttr "leg_r_bone03_guideShape.wp" "curveShape10.cp[1]";
relationship "link" ":lightLinker1" ":initialShadingGroup.message" ":defaultLightSet.message";
relationship "link" ":lightLinker1" ":initialParticleSE.message" ":defaultLightSet.message";
relationship "shadowLink" ":lightLinker1" ":initialShadingGroup.message" ":defaultLightSet.message";
relationship "shadowLink" ":lightLinker1" ":initialParticleSE.message" ":defaultLightSet.message";
connectAttr "layerManager.dli[0]" "defaultLayer.id";
connectAttr "renderLayerManager.rlmi[0]" "defaultRenderLayer.rlid";
connectAttr "global_ctrl.l_arm" "l_arm_rev.ix";
connectAttr "global_ctrl.r_arm" "r_arm_rev.ix";
connectAttr "global_ctrl.l_leg" "l_leg_rev.ix";
connectAttr "global_ctrl.r_leg" "r_leg_rev.ix";
connectAttr "upperleg_r_fk_ctrl.body_translate" "upperleg_r_fk_ctrl_space_translate_blm.tgt[0].wgt"
		;
connectAttr "upperleg_r_fk_ctrl_body_space.m" "upperleg_r_fk_ctrl_space_translate_blm.tgt[0].tmat"
		;
connectAttr "upperleg_r_fk_ctrl.global_translate" "upperleg_r_fk_ctrl_space_translate_blm.tgt[1].wgt"
		;
connectAttr "upperleg_r_fk_ctrl_global_space.m" "upperleg_r_fk_ctrl_space_translate_blm.tgt[1].tmat"
		;
connectAttr "upperleg_r_fk_ctrl.body_rotate" "upperleg_r_fk_ctrl_space_rotate_blm.tgt[0].wgt"
		;
connectAttr "upperleg_r_fk_ctrl_body_space.m" "upperleg_r_fk_ctrl_space_rotate_blm.tgt[0].tmat"
		;
connectAttr "upperleg_r_fk_ctrl.global_rotate" "upperleg_r_fk_ctrl_space_rotate_blm.tgt[1].wgt"
		;
connectAttr "upperleg_r_fk_ctrl_global_space.m" "upperleg_r_fk_ctrl_space_rotate_blm.tgt[1].tmat"
		;
connectAttr "upperleg_r_fk_ctrl_space_translate_blm.omat" "upperleg_r_fk_ctrl_space_translate_dmm.imat"
		;
connectAttr "upperleg_r_fk_ctrl_space_rotate_blm.omat" "upperleg_r_fk_ctrl_space_rotate_dmm.imat"
		;
connectAttr "body_ctrl.wm" "body_cnst_mm.i[1]";
connectAttr "upperleg_r_fk_ctrl_body_space.pim" "body_cnst_mm.i[2]";
connectAttr "body_cnst_mm.o" "body_cnst_dmm.imat";
connectAttr "upperleg_r_fk_ctrl_body_space.ro" "body_cnst_dmm.ro";
connectAttr "main_space.wm" "main_cnst_mm.i[1]";
connectAttr "upperleg_r_fk_ctrl_global_space.pim" "main_cnst_mm.i[2]";
connectAttr "main_cnst_mm.o" "main_cnst_dmm.imat";
connectAttr "upperleg_r_fk_ctrl_global_space.ro" "main_cnst_dmm.ro";
connectAttr "pelvis_ctrl.wm" "pelvis_cnst_mm.i[1]";
connectAttr "upperleg_r_fk_ctrl_zero.pim" "pelvis_cnst_mm.i[2]";
connectAttr "pelvis_cnst_mm.o" "pelvis_cnst_dmm.imat";
connectAttr "upperleg_r_fk_ctrl_zero.ro" "pelvis_cnst_dmm.ro";
connectAttr "upperleg_r_fk_ctrl.iog" "leg_r_fk_controls.dsm" -na;
connectAttr "lowerleg_r_fk_ctrl.iog" "leg_r_fk_controls.dsm" -na;
connectAttr "foot_r_ik_ctrl.wm" "foot_r_ik_cnst_mm.i[1]";
connectAttr "ankle_r_ik_srt_zero.pim" "foot_r_ik_cnst_mm.i[2]";
connectAttr "foot_r_ik_cnst_mm.o" "foot_r_ik_cnst_dmm.imat";
connectAttr "ankle_r_ik_srt_zero.ro" "foot_r_ik_cnst_dmm.ro";
connectAttr "leg_r_pv_ik_ctrl.body" "leg_r_pv_ik_ctrl_space_blm.tgt[0].wgt";
connectAttr "leg_r_pv_ik_ctrl_body_space.m" "leg_r_pv_ik_ctrl_space_blm.tgt[0].tmat"
		;
connectAttr "leg_r_pv_ik_ctrl.global" "leg_r_pv_ik_ctrl_space_blm.tgt[1].wgt";
connectAttr "leg_r_pv_ik_ctrl_global_space.m" "leg_r_pv_ik_ctrl_space_blm.tgt[1].tmat"
		;
connectAttr "leg_r_pv_ik_ctrl.foot" "leg_r_pv_ik_ctrl_space_blm.tgt[2].wgt";
connectAttr "leg_r_pv_ik_ctrl_foot_space.m" "leg_r_pv_ik_ctrl_space_blm.tgt[2].tmat"
		;
connectAttr "leg_r_pv_ik_ctrl_space_blm.omat" "leg_r_pv_ik_ctrl_space_dmm.imat";
connectAttr "body_ctrl.wm" "body_cnst_mm1.i[1]";
connectAttr "leg_r_pv_ik_ctrl_body_space.pim" "body_cnst_mm1.i[2]";
connectAttr "body_cnst_mm1.o" "body_cnst_dmm1.imat";
connectAttr "leg_r_pv_ik_ctrl_body_space.ro" "body_cnst_dmm1.ro";
connectAttr "main_space.wm" "main_cnst_mm1.i[1]";
connectAttr "leg_r_pv_ik_ctrl_global_space.pim" "main_cnst_mm1.i[2]";
connectAttr "main_cnst_mm1.o" "main_cnst_dmm1.imat";
connectAttr "leg_r_pv_ik_ctrl_global_space.ro" "main_cnst_dmm1.ro";
connectAttr "foot_r_ik_ctrl.wm" "foot_r_ik_cnst_mm1.i[1]";
connectAttr "leg_r_pv_ik_ctrl_foot_space.pim" "foot_r_ik_cnst_mm1.i[2]";
connectAttr "foot_r_ik_cnst_mm1.o" "foot_r_ik_cnst_dmm1.imat";
connectAttr "leg_r_pv_ik_ctrl_foot_space.ro" "foot_r_ik_cnst_dmm1.ro";
connectAttr "pelvis_ctrl.wm" "pelvis_cnst_mm1.i[1]";
connectAttr "leg_01_r_ik_jnt.pim" "pelvis_cnst_mm1.i[2]";
connectAttr "pelvis_cnst_mm1.o" "pelvis_cnst_dmm1.imat";
connectAttr "pelvis_cnst_mm1.o" "pelvis_jo_cnst_mm.i[0]";
connectAttr "pelvis_jo_cnst_mm.o" "pelvis_jo_cnst_dmm.imat";
connectAttr "leg_01_r_ik_jnt.ro" "pelvis_jo_cnst_dmm.ro";
connectAttr "foot_r_ik_ctrl.wm" "foot_r_ik_cnst_mm2.i[1]";
connectAttr "ankle_r_ik_footroll_srt_zero.pim" "foot_r_ik_cnst_mm2.i[2]";
connectAttr "foot_r_ik_cnst_mm2.o" "foot_r_ik_cnst_dmm2.imat";
connectAttr "ankle_r_ik_footroll_srt_zero.ro" "foot_r_ik_cnst_dmm2.ro";
connectAttr "pelvis_ctrl.wm" "pelvis_cnst_mm2.i[1]";
connectAttr "leg_01_r_ik_footroll_jnt.pim" "pelvis_cnst_mm2.i[2]";
connectAttr "pelvis_cnst_mm2.o" "pelvis_cnst_dmm2.imat";
connectAttr "pelvis_cnst_mm2.o" "pelvis_jo_cnst_mm1.i[0]";
connectAttr "pelvis_jo_cnst_mm1.o" "pelvis_jo_cnst_dmm1.imat";
connectAttr "leg_01_r_ik_footroll_jnt.ro" "pelvis_jo_cnst_dmm1.ro";
connectAttr "leg_01_r_fk_srt.m" "leg_01_r_ikfk_ikfk_tmp_blm.imat";
connectAttr "leg_01_r_ik_srt.m" "leg_01_r_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.r_leg" "leg_01_r_ikfk_ikfk_tmp_blm.env";
connectAttr "leg_01_r_ikfk_ikfk_tmp_blm.omat" "leg_01_r_ikfk_dmm.imat";
connectAttr "leg_02_r_fk_srt.m" "leg_02_r_ikfk_ikfk_tmp_blm.imat";
connectAttr "leg_02_r_ik_srt.m" "leg_02_r_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.r_leg" "leg_02_r_ikfk_ikfk_tmp_blm.env";
connectAttr "leg_02_r_ikfk_ikfk_tmp_blm.omat" "leg_02_r_ikfk_dmm.imat";
connectAttr "leg_03_r_fk_srt.m" "leg_03_r_ikfk_ikfk_tmp_blm.imat";
connectAttr "leg_03_r_ik_srt.m" "leg_03_r_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.r_leg" "leg_03_r_ikfk_ikfk_tmp_blm.env";
connectAttr "leg_03_r_ikfk_ikfk_tmp_blm.omat" "leg_03_r_ikfk_dmm.imat";
connectAttr "leg_01_r_ik_jnt.wm" "leg_01_r_ik_cnst_mm.i[1]";
connectAttr "leg_01_r_ik_srt.pim" "leg_01_r_ik_cnst_mm.i[2]";
connectAttr "leg_01_r_ik_cnst_mm.o" "leg_01_r_ik_cnst_dmm.imat";
connectAttr "leg_01_r_ik_srt.ro" "leg_01_r_ik_cnst_dmm.ro";
connectAttr "upperleg_r_fk_ctrl.wm" "upperleg_r_fk_cnst_mm.i[1]";
connectAttr "leg_01_r_fk_srt.pim" "upperleg_r_fk_cnst_mm.i[2]";
connectAttr "upperleg_r_fk_cnst_mm.o" "upperleg_r_fk_cnst_dmm.imat";
connectAttr "leg_01_r_fk_srt.ro" "upperleg_r_fk_cnst_dmm.ro";
connectAttr "leg_02_r_ik_jnt.wm" "leg_02_r_ik_cnst_mm.i[1]";
connectAttr "leg_02_r_ik_srt.pim" "leg_02_r_ik_cnst_mm.i[2]";
connectAttr "leg_02_r_ik_cnst_mm.o" "leg_02_r_ik_cnst_dmm.imat";
connectAttr "leg_02_r_ik_srt.ro" "leg_02_r_ik_cnst_dmm.ro";
connectAttr "lowerleg_r_fk_ctrl.wm" "lowerleg_r_fk_cnst_mm.i[1]";
connectAttr "leg_02_r_fk_srt.pim" "lowerleg_r_fk_cnst_mm.i[2]";
connectAttr "lowerleg_r_fk_cnst_mm.o" "lowerleg_r_fk_cnst_dmm.imat";
connectAttr "leg_02_r_fk_srt.ro" "lowerleg_r_fk_cnst_dmm.ro";
connectAttr "leg_03_r_ik_jnt.wm" "leg_03_r_ik_cnst_mm.i[1]";
connectAttr "leg_03_r_ik_srt.pim" "leg_03_r_ik_cnst_mm.i[2]";
connectAttr "leg_03_r_ik_cnst_mm.o" "leg_03_r_ik_cnst_dmm.imat";
connectAttr "leg_03_r_ik_srt.ro" "leg_03_r_ik_cnst_dmm.ro";
connectAttr "ankle_r_fk_srt.wm" "ankle_r_fk_cnst_mm.i[1]";
connectAttr "leg_03_r_fk_srt.pim" "ankle_r_fk_cnst_mm.i[2]";
connectAttr "ankle_r_fk_cnst_mm.o" "ankle_r_fk_cnst_dmm.imat";
connectAttr "leg_03_r_fk_srt.ro" "ankle_r_fk_cnst_dmm.ro";
connectAttr "upperleg_r_fk_ctrl.iog" "leg_r_module_controls.dsm" -na;
connectAttr "lowerleg_r_fk_ctrl.iog" "leg_r_module_controls.dsm" -na;
connectAttr "leg_r_pv_ik_ctrl.iog" "leg_r_module_controls.dsm" -na;
connectAttr "leg_r_fk_controls.msg" "leg_r_module_controls.dnsm" -na;
connectAttr "upperleg_l_fk_ctrl.body_translate" "upperleg_l_fk_ctrl_space_translate_blm.tgt[0].wgt"
		;
connectAttr "upperleg_l_fk_ctrl_body_space.m" "upperleg_l_fk_ctrl_space_translate_blm.tgt[0].tmat"
		;
connectAttr "upperleg_l_fk_ctrl.global_translate" "upperleg_l_fk_ctrl_space_translate_blm.tgt[1].wgt"
		;
connectAttr "upperleg_l_fk_ctrl_global_space.m" "upperleg_l_fk_ctrl_space_translate_blm.tgt[1].tmat"
		;
connectAttr "upperleg_l_fk_ctrl.body_rotate" "upperleg_l_fk_ctrl_space_rotate_blm.tgt[0].wgt"
		;
connectAttr "upperleg_l_fk_ctrl_body_space.m" "upperleg_l_fk_ctrl_space_rotate_blm.tgt[0].tmat"
		;
connectAttr "upperleg_l_fk_ctrl.global_rotate" "upperleg_l_fk_ctrl_space_rotate_blm.tgt[1].wgt"
		;
connectAttr "upperleg_l_fk_ctrl_global_space.m" "upperleg_l_fk_ctrl_space_rotate_blm.tgt[1].tmat"
		;
connectAttr "upperleg_l_fk_ctrl_space_translate_blm.omat" "upperleg_l_fk_ctrl_space_translate_dmm.imat"
		;
connectAttr "upperleg_l_fk_ctrl_space_rotate_blm.omat" "upperleg_l_fk_ctrl_space_rotate_dmm.imat"
		;
connectAttr "body_ctrl.wm" "body_cnst_mm2.i[1]";
connectAttr "upperleg_l_fk_ctrl_body_space.pim" "body_cnst_mm2.i[2]";
connectAttr "body_cnst_mm2.o" "body_cnst_dmm2.imat";
connectAttr "upperleg_l_fk_ctrl_body_space.ro" "body_cnst_dmm2.ro";
connectAttr "main_space.wm" "main_cnst_mm2.i[1]";
connectAttr "upperleg_l_fk_ctrl_global_space.pim" "main_cnst_mm2.i[2]";
connectAttr "main_cnst_mm2.o" "main_cnst_dmm2.imat";
connectAttr "upperleg_l_fk_ctrl_global_space.ro" "main_cnst_dmm2.ro";
connectAttr "pelvis_ctrl.wm" "pelvis_cnst_mm3.i[1]";
connectAttr "upperleg_l_fk_ctrl_zero.pim" "pelvis_cnst_mm3.i[2]";
connectAttr "pelvis_cnst_mm3.o" "pelvis_cnst_dmm3.imat";
connectAttr "upperleg_l_fk_ctrl_zero.ro" "pelvis_cnst_dmm3.ro";
connectAttr "upperleg_l_fk_ctrl.iog" "leg_l_fk_controls.dsm" -na;
connectAttr "lowerleg_l_fk_ctrl.iog" "leg_l_fk_controls.dsm" -na;
connectAttr "foot_l_ik_ctrl.wm" "foot_l_ik_cnst_mm.i[1]";
connectAttr "ankle_l_ik_srt_zero.pim" "foot_l_ik_cnst_mm.i[2]";
connectAttr "foot_l_ik_cnst_mm.o" "foot_l_ik_cnst_dmm.imat";
connectAttr "ankle_l_ik_srt_zero.ro" "foot_l_ik_cnst_dmm.ro";
connectAttr "leg_l_pv_ik_ctrl.body" "leg_l_pv_ik_ctrl_space_blm.tgt[0].wgt";
connectAttr "leg_l_pv_ik_ctrl_body_space.m" "leg_l_pv_ik_ctrl_space_blm.tgt[0].tmat"
		;
connectAttr "leg_l_pv_ik_ctrl.global" "leg_l_pv_ik_ctrl_space_blm.tgt[1].wgt";
connectAttr "leg_l_pv_ik_ctrl_global_space.m" "leg_l_pv_ik_ctrl_space_blm.tgt[1].tmat"
		;
connectAttr "leg_l_pv_ik_ctrl.foot" "leg_l_pv_ik_ctrl_space_blm.tgt[2].wgt";
connectAttr "leg_l_pv_ik_ctrl_foot_space.m" "leg_l_pv_ik_ctrl_space_blm.tgt[2].tmat"
		;
connectAttr "leg_l_pv_ik_ctrl_space_blm.omat" "leg_l_pv_ik_ctrl_space_dmm.imat";
connectAttr "body_ctrl.wm" "body_cnst_mm3.i[1]";
connectAttr "leg_l_pv_ik_ctrl_body_space.pim" "body_cnst_mm3.i[2]";
connectAttr "body_cnst_mm3.o" "body_cnst_dmm3.imat";
connectAttr "leg_l_pv_ik_ctrl_body_space.ro" "body_cnst_dmm3.ro";
connectAttr "main_space.wm" "main_cnst_mm3.i[1]";
connectAttr "leg_l_pv_ik_ctrl_global_space.pim" "main_cnst_mm3.i[2]";
connectAttr "main_cnst_mm3.o" "main_cnst_dmm3.imat";
connectAttr "leg_l_pv_ik_ctrl_global_space.ro" "main_cnst_dmm3.ro";
connectAttr "foot_l_ik_ctrl.wm" "foot_l_ik_cnst_mm1.i[1]";
connectAttr "leg_l_pv_ik_ctrl_foot_space.pim" "foot_l_ik_cnst_mm1.i[2]";
connectAttr "foot_l_ik_cnst_mm1.o" "foot_l_ik_cnst_dmm1.imat";
connectAttr "leg_l_pv_ik_ctrl_foot_space.ro" "foot_l_ik_cnst_dmm1.ro";
connectAttr "pelvis_ctrl.wm" "pelvis_cnst_mm4.i[1]";
connectAttr "leg_01_l_ik_jnt.pim" "pelvis_cnst_mm4.i[2]";
connectAttr "pelvis_cnst_mm4.o" "pelvis_cnst_dmm4.imat";
connectAttr "pelvis_cnst_mm4.o" "pelvis_jo_cnst_mm2.i[0]";
connectAttr "pelvis_jo_cnst_mm2.o" "pelvis_jo_cnst_dmm2.imat";
connectAttr "leg_01_l_ik_jnt.ro" "pelvis_jo_cnst_dmm2.ro";
connectAttr "foot_l_ik_ctrl.wm" "foot_l_ik_cnst_mm2.i[1]";
connectAttr "ankle_l_ik_footroll_srt_zero.pim" "foot_l_ik_cnst_mm2.i[2]";
connectAttr "foot_l_ik_cnst_mm2.o" "foot_l_ik_cnst_dmm2.imat";
connectAttr "ankle_l_ik_footroll_srt_zero.ro" "foot_l_ik_cnst_dmm2.ro";
connectAttr "pelvis_ctrl.wm" "pelvis_cnst_mm5.i[1]";
connectAttr "leg_01_l_ik_footroll_jnt.pim" "pelvis_cnst_mm5.i[2]";
connectAttr "pelvis_cnst_mm5.o" "pelvis_cnst_dmm5.imat";
connectAttr "pelvis_cnst_mm5.o" "pelvis_jo_cnst_mm3.i[0]";
connectAttr "pelvis_jo_cnst_mm3.o" "pelvis_jo_cnst_dmm3.imat";
connectAttr "leg_01_l_ik_footroll_jnt.ro" "pelvis_jo_cnst_dmm3.ro";
connectAttr "leg_01_l_fk_srt.m" "leg_01_l_ikfk_ikfk_tmp_blm.imat";
connectAttr "leg_01_l_ik_srt.m" "leg_01_l_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.l_leg" "leg_01_l_ikfk_ikfk_tmp_blm.env";
connectAttr "leg_01_l_ikfk_ikfk_tmp_blm.omat" "leg_01_l_ikfk_dmm.imat";
connectAttr "leg_02_l_fk_srt.m" "leg_02_l_ikfk_ikfk_tmp_blm.imat";
connectAttr "leg_02_l_ik_srt.m" "leg_02_l_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.l_leg" "leg_02_l_ikfk_ikfk_tmp_blm.env";
connectAttr "leg_02_l_ikfk_ikfk_tmp_blm.omat" "leg_02_l_ikfk_dmm.imat";
connectAttr "leg_03_l_fk_srt.m" "leg_03_l_ikfk_ikfk_tmp_blm.imat";
connectAttr "leg_03_l_ik_srt.m" "leg_03_l_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.l_leg" "leg_03_l_ikfk_ikfk_tmp_blm.env";
connectAttr "leg_03_l_ikfk_ikfk_tmp_blm.omat" "leg_03_l_ikfk_dmm.imat";
connectAttr "leg_01_l_ik_jnt.wm" "leg_01_l_ik_cnst_mm.i[1]";
connectAttr "leg_01_l_ik_srt.pim" "leg_01_l_ik_cnst_mm.i[2]";
connectAttr "leg_01_l_ik_cnst_mm.o" "leg_01_l_ik_cnst_dmm.imat";
connectAttr "leg_01_l_ik_srt.ro" "leg_01_l_ik_cnst_dmm.ro";
connectAttr "upperleg_l_fk_ctrl.wm" "upperleg_l_fk_cnst_mm.i[1]";
connectAttr "leg_01_l_fk_srt.pim" "upperleg_l_fk_cnst_mm.i[2]";
connectAttr "upperleg_l_fk_cnst_mm.o" "upperleg_l_fk_cnst_dmm.imat";
connectAttr "leg_01_l_fk_srt.ro" "upperleg_l_fk_cnst_dmm.ro";
connectAttr "leg_02_l_ik_jnt.wm" "leg_02_l_ik_cnst_mm.i[1]";
connectAttr "leg_02_l_ik_srt.pim" "leg_02_l_ik_cnst_mm.i[2]";
connectAttr "leg_02_l_ik_cnst_mm.o" "leg_02_l_ik_cnst_dmm.imat";
connectAttr "leg_02_l_ik_srt.ro" "leg_02_l_ik_cnst_dmm.ro";
connectAttr "lowerleg_l_fk_ctrl.wm" "lowerleg_l_fk_cnst_mm.i[1]";
connectAttr "leg_02_l_fk_srt.pim" "lowerleg_l_fk_cnst_mm.i[2]";
connectAttr "lowerleg_l_fk_cnst_mm.o" "lowerleg_l_fk_cnst_dmm.imat";
connectAttr "leg_02_l_fk_srt.ro" "lowerleg_l_fk_cnst_dmm.ro";
connectAttr "leg_03_l_ik_jnt.wm" "leg_03_l_ik_cnst_mm.i[1]";
connectAttr "leg_03_l_ik_srt.pim" "leg_03_l_ik_cnst_mm.i[2]";
connectAttr "leg_03_l_ik_cnst_mm.o" "leg_03_l_ik_cnst_dmm.imat";
connectAttr "leg_03_l_ik_srt.ro" "leg_03_l_ik_cnst_dmm.ro";
connectAttr "ankle_l_fk_srt.wm" "ankle_l_fk_cnst_mm.i[1]";
connectAttr "leg_03_l_fk_srt.pim" "ankle_l_fk_cnst_mm.i[2]";
connectAttr "ankle_l_fk_cnst_mm.o" "ankle_l_fk_cnst_dmm.imat";
connectAttr "leg_03_l_fk_srt.ro" "ankle_l_fk_cnst_dmm.ro";
connectAttr "upperleg_l_fk_ctrl.iog" "leg_l_module_controls.dsm" -na;
connectAttr "lowerleg_l_fk_ctrl.iog" "leg_l_module_controls.dsm" -na;
connectAttr "leg_l_pv_ik_ctrl.iog" "leg_l_module_controls.dsm" -na;
connectAttr "leg_l_fk_controls.msg" "leg_l_module_controls.dnsm" -na;
connectAttr "spine_03_ctrl.wm" "spine_03_cnst_mm.i[1]";
connectAttr "clavicle_r_ctrl_zero.pim" "spine_03_cnst_mm.i[2]";
connectAttr "spine_03_cnst_mm.o" "spine_03_cnst_dmm.imat";
connectAttr "clavicle_r_ctrl_zero.ro" "spine_03_cnst_dmm.ro";
connectAttr "clavicle_r_ctrl.iog" "clavicle_r_module_controls.dsm" -na;
connectAttr "spine_03_ctrl.wm" "spine_03_cnst_mm1.i[1]";
connectAttr "clavicle_l_ctrl_zero.pim" "spine_03_cnst_mm1.i[2]";
connectAttr "spine_03_cnst_mm1.o" "spine_03_cnst_dmm1.imat";
connectAttr "clavicle_l_ctrl_zero.ro" "spine_03_cnst_dmm1.ro";
connectAttr "clavicle_l_ctrl.iog" "clavicle_l_module_controls.dsm" -na;
connectAttr "upperarm_r_fk_ctrl.clavicle_translate" "upperarm_r_fk_ctrl_space_translate_blm.tgt[0].wgt"
		;
connectAttr "upperarm_r_fk_ctrl_clavicle_space.m" "upperarm_r_fk_ctrl_space_translate_blm.tgt[0].tmat"
		;
connectAttr "upperarm_r_fk_ctrl.body_translate" "upperarm_r_fk_ctrl_space_translate_blm.tgt[1].wgt"
		;
connectAttr "upperarm_r_fk_ctrl_body_space.m" "upperarm_r_fk_ctrl_space_translate_blm.tgt[1].tmat"
		;
connectAttr "upperarm_r_fk_ctrl.global_translate" "upperarm_r_fk_ctrl_space_translate_blm.tgt[2].wgt"
		;
connectAttr "upperarm_r_fk_ctrl_global_space.m" "upperarm_r_fk_ctrl_space_translate_blm.tgt[2].tmat"
		;
connectAttr "upperarm_r_fk_ctrl.clavicle_rotate" "upperarm_r_fk_ctrl_space_rotate_blm.tgt[0].wgt"
		;
connectAttr "upperarm_r_fk_ctrl_clavicle_space.m" "upperarm_r_fk_ctrl_space_rotate_blm.tgt[0].tmat"
		;
connectAttr "upperarm_r_fk_ctrl.body_rotate" "upperarm_r_fk_ctrl_space_rotate_blm.tgt[1].wgt"
		;
connectAttr "upperarm_r_fk_ctrl_body_space.m" "upperarm_r_fk_ctrl_space_rotate_blm.tgt[1].tmat"
		;
connectAttr "upperarm_r_fk_ctrl.global_rotate" "upperarm_r_fk_ctrl_space_rotate_blm.tgt[2].wgt"
		;
connectAttr "upperarm_r_fk_ctrl_global_space.m" "upperarm_r_fk_ctrl_space_rotate_blm.tgt[2].tmat"
		;
connectAttr "upperarm_r_fk_ctrl_space_translate_blm.omat" "upperarm_r_fk_ctrl_space_translate_dmm.imat"
		;
connectAttr "upperarm_r_fk_ctrl_space_rotate_blm.omat" "upperarm_r_fk_ctrl_space_rotate_dmm.imat"
		;
connectAttr "clavicle_r_ctrl.wm" "clavicle_r_cnst_mm.i[1]";
connectAttr "upperarm_r_fk_ctrl_clavicle_space.pim" "clavicle_r_cnst_mm.i[2]";
connectAttr "clavicle_r_cnst_mm.o" "clavicle_r_cnst_dmm.imat";
connectAttr "upperarm_r_fk_ctrl_clavicle_space.ro" "clavicle_r_cnst_dmm.ro";
connectAttr "body_ctrl.wm" "body_cnst_mm4.i[1]";
connectAttr "upperarm_r_fk_ctrl_body_space.pim" "body_cnst_mm4.i[2]";
connectAttr "body_cnst_mm4.o" "body_cnst_dmm4.imat";
connectAttr "upperarm_r_fk_ctrl_body_space.ro" "body_cnst_dmm4.ro";
connectAttr "main_space.wm" "main_cnst_mm4.i[1]";
connectAttr "upperarm_r_fk_ctrl_global_space.pim" "main_cnst_mm4.i[2]";
connectAttr "main_cnst_mm4.o" "main_cnst_dmm4.imat";
connectAttr "upperarm_r_fk_ctrl_global_space.ro" "main_cnst_dmm4.ro";
connectAttr "clavicle_r_ctrl.wm" "clavicle_r_cnst_mm1.i[1]";
connectAttr "upperarm_r_fk_ctrl_zero.pim" "clavicle_r_cnst_mm1.i[2]";
connectAttr "clavicle_r_cnst_mm1.o" "clavicle_r_cnst_dmm1.imat";
connectAttr "upperarm_r_fk_ctrl_zero.ro" "clavicle_r_cnst_dmm1.ro";
connectAttr "upperarm_r_fk_ctrl.length" "lowerarm_r_fk_ctrl_fk_length_mdv.i2x";
connectAttr "upperarm_r_fk_ctrl.length" "lowerarm_r_fk_ctrl_fk_length_mdv.i2y";
connectAttr "upperarm_r_fk_ctrl.length" "lowerarm_r_fk_ctrl_fk_length_mdv.i2z";
connectAttr "lowerarm_r_fk_ctrl.length" "wrist_r_fk_srt_fk_length_mdv.i2x";
connectAttr "lowerarm_r_fk_ctrl.length" "wrist_r_fk_srt_fk_length_mdv.i2y";
connectAttr "lowerarm_r_fk_ctrl.length" "wrist_r_fk_srt_fk_length_mdv.i2z";
connectAttr "upperarm_r_fk_ctrl.iog" "arm_r_fk_controls.dsm" -na;
connectAttr "lowerarm_r_fk_ctrl.iog" "arm_r_fk_controls.dsm" -na;
connectAttr "hand_01_r_ik_srt.wm" "hand_01_r_ik_cnst_mm.i[1]";
connectAttr "wrist_r_ik_srt_zero.pim" "hand_01_r_ik_cnst_mm.i[2]";
connectAttr "hand_01_r_ik_cnst_mm.o" "hand_01_r_ik_cnst_dmm.imat";
connectAttr "wrist_r_ik_srt_zero.ro" "hand_01_r_ik_cnst_dmm.ro";
connectAttr "arm_r_pv_ik_ctrl.clavicle" "arm_r_pv_ik_ctrl_space_blm.tgt[0].wgt";
connectAttr "arm_r_pv_ik_ctrl_clavicle_space.m" "arm_r_pv_ik_ctrl_space_blm.tgt[0].tmat"
		;
connectAttr "arm_r_pv_ik_ctrl.body" "arm_r_pv_ik_ctrl_space_blm.tgt[1].wgt";
connectAttr "arm_r_pv_ik_ctrl_body_space.m" "arm_r_pv_ik_ctrl_space_blm.tgt[1].tmat"
		;
connectAttr "arm_r_pv_ik_ctrl.global" "arm_r_pv_ik_ctrl_space_blm.tgt[2].wgt";
connectAttr "arm_r_pv_ik_ctrl_global_space.m" "arm_r_pv_ik_ctrl_space_blm.tgt[2].tmat"
		;
connectAttr "arm_r_pv_ik_ctrl.hand" "arm_r_pv_ik_ctrl_space_blm.tgt[3].wgt";
connectAttr "arm_r_pv_ik_ctrl_hand_space.m" "arm_r_pv_ik_ctrl_space_blm.tgt[3].tmat"
		;
connectAttr "arm_r_pv_ik_ctrl_space_blm.omat" "arm_r_pv_ik_ctrl_space_dmm.imat";
connectAttr "clavicle_r_ctrl.wm" "clavicle_r_cnst_mm2.i[1]";
connectAttr "arm_r_pv_ik_ctrl_clavicle_space.pim" "clavicle_r_cnst_mm2.i[2]";
connectAttr "clavicle_r_cnst_mm2.o" "clavicle_r_cnst_dmm2.imat";
connectAttr "arm_r_pv_ik_ctrl_clavicle_space.ro" "clavicle_r_cnst_dmm2.ro";
connectAttr "body_ctrl.wm" "body_cnst_mm5.i[1]";
connectAttr "arm_r_pv_ik_ctrl_body_space.pim" "body_cnst_mm5.i[2]";
connectAttr "body_cnst_mm5.o" "body_cnst_dmm5.imat";
connectAttr "arm_r_pv_ik_ctrl_body_space.ro" "body_cnst_dmm5.ro";
connectAttr "main_space.wm" "main_cnst_mm5.i[1]";
connectAttr "arm_r_pv_ik_ctrl_global_space.pim" "main_cnst_mm5.i[2]";
connectAttr "main_cnst_mm5.o" "main_cnst_dmm5.imat";
connectAttr "arm_r_pv_ik_ctrl_global_space.ro" "main_cnst_dmm5.ro";
connectAttr "hand_01_r_ik_srt.wm" "hand_01_r_ik_cnst_mm1.i[1]";
connectAttr "arm_r_pv_ik_ctrl_hand_space.pim" "hand_01_r_ik_cnst_mm1.i[2]";
connectAttr "hand_01_r_ik_cnst_mm1.o" "hand_01_r_ik_cnst_dmm1.imat";
connectAttr "arm_r_pv_ik_ctrl_hand_space.ro" "hand_01_r_ik_cnst_dmm1.ro";
connectAttr "clavicle_r_ctrl.wm" "clavicle_r_cnst_mm3.i[1]";
connectAttr "arm_01_r_ik_jnt.pim" "clavicle_r_cnst_mm3.i[2]";
connectAttr "clavicle_r_cnst_mm3.o" "clavicle_r_cnst_dmm3.imat";
connectAttr "clavicle_r_cnst_mm3.o" "clavicle_r_jo_cnst_mm.i[0]";
connectAttr "clavicle_r_jo_cnst_mm.o" "clavicle_r_jo_cnst_dmm.imat";
connectAttr "arm_01_r_ik_jnt.ro" "clavicle_r_jo_cnst_dmm.ro";
connectAttr "arm_03_r_ik_stretch_end_srt.wm" "arm_01_r_ik_stretch_mm.i[0]";
connectAttr "arm_01_r_ik_stretch_srt.wim" "arm_01_r_ik_stretch_mm.i[1]";
connectAttr "arm_01_r_ik_stretch_mm.o" "arm_01_r_ik_stretch_dmm.imat";
connectAttr "arm_01_r_ik_stretch_dmm.ot" "arm_01_r_ik_stretch_dist.p1";
connectAttr "arm_02_r_ik_stretch_length_mdl.o" "arm_01_r_ik_stretch_length_pma.i1[0]"
		;
connectAttr "arm_03_r_ik_stretch_length_mdl.o" "arm_01_r_ik_stretch_length_pma.i1[1]"
		;
connectAttr "arm_r_pv_ik_ctrl.upperLength" "arm_02_r_ik_stretch_length_mdl.i2";
connectAttr "arm_r_pv_ik_ctrl.lowerLength" "arm_03_r_ik_stretch_length_mdl.i2";
connectAttr "arm_01_r_ik_stretch_dist.d" "arm_01_r_ik_stretch_ratio_mdv.i1x";
connectAttr "arm_01_r_ik_stretch_length_pma.o1" "arm_01_r_ik_stretch_ratio_mdv.i2x"
		;
connectAttr "arm_01_r_ik_stretch_ratio_mdv.ox" "arm_01_r_ik_stretch_ratio_cnd.ft"
		;
connectAttr "arm_01_r_ik_stretch_ratio_mdv.ox" "arm_01_r_ik_stretch_ratio_cnd.ctr"
		;
connectAttr "arm_01_r_ik_stretch_ratio_cnd.ocr" "arm_01_r_ik_stretch_factor_bla.i[1]"
		;
connectAttr "arm_r_pv_ik_ctrl.stretch" "arm_01_r_ik_stretch_factor_bla.ab";
connectAttr "arm_01_r_ik_stretch_factor_bla.o" "arm_02_r_ik_stretch_scale_mdl.i1"
		;
connectAttr "arm_r_pv_ik_ctrl.upperLength" "arm_02_r_ik_stretch_scale_mdl.i2";
connectAttr "arm_02_r_ik_stretch_scale_mdl.o" "arm_02_r_ik_stretch_translate_mdv.i2x"
		;
connectAttr "arm_02_r_ik_stretch_scale_mdl.o" "arm_02_r_ik_stretch_translate_mdv.i2y"
		;
connectAttr "arm_02_r_ik_stretch_scale_mdl.o" "arm_02_r_ik_stretch_translate_mdv.i2z"
		;
connectAttr "arm_01_r_ik_stretch_factor_bla.o" "arm_03_r_ik_stretch_scale_mdl.i1"
		;
connectAttr "arm_r_pv_ik_ctrl.lowerLength" "arm_03_r_ik_stretch_scale_mdl.i2";
connectAttr "arm_03_r_ik_stretch_scale_mdl.o" "arm_03_r_ik_stretch_translate_mdv.i2x"
		;
connectAttr "arm_03_r_ik_stretch_scale_mdl.o" "arm_03_r_ik_stretch_translate_mdv.i2y"
		;
connectAttr "arm_03_r_ik_stretch_scale_mdl.o" "arm_03_r_ik_stretch_translate_mdv.i2z"
		;
connectAttr "arm_01_r_fk_srt.m" "arm_01_r_ikfk_ikfk_tmp_blm.imat";
connectAttr "arm_01_r_ik_srt.m" "arm_01_r_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.r_arm" "arm_01_r_ikfk_ikfk_tmp_blm.env";
connectAttr "arm_01_r_ikfk_ikfk_tmp_blm.omat" "arm_01_r_ikfk_dmm.imat";
connectAttr "arm_02_r_fk_srt.m" "arm_02_r_ikfk_ikfk_tmp_blm.imat";
connectAttr "arm_02_r_ik_srt.m" "arm_02_r_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.r_arm" "arm_02_r_ikfk_ikfk_tmp_blm.env";
connectAttr "arm_02_r_ikfk_ikfk_tmp_blm.omat" "arm_02_r_ikfk_dmm.imat";
connectAttr "arm_03_r_fk_srt.m" "arm_03_r_ikfk_ikfk_tmp_blm.imat";
connectAttr "arm_03_r_ik_srt.m" "arm_03_r_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.r_arm" "arm_03_r_ikfk_ikfk_tmp_blm.env";
connectAttr "arm_03_r_ikfk_ikfk_tmp_blm.omat" "arm_03_r_ikfk_dmm.imat";
connectAttr "arm_01_r_ik_jnt.wm" "arm_01_r_ik_cnst_mm.i[1]";
connectAttr "arm_01_r_ik_srt.pim" "arm_01_r_ik_cnst_mm.i[2]";
connectAttr "arm_01_r_ik_cnst_mm.o" "arm_01_r_ik_cnst_dmm.imat";
connectAttr "arm_01_r_ik_srt.ro" "arm_01_r_ik_cnst_dmm.ro";
connectAttr "upperarm_r_fk_ctrl.wm" "upperarm_r_fk_cnst_mm.i[1]";
connectAttr "arm_01_r_fk_srt.pim" "upperarm_r_fk_cnst_mm.i[2]";
connectAttr "upperarm_r_fk_cnst_mm.o" "upperarm_r_fk_cnst_dmm.imat";
connectAttr "arm_01_r_fk_srt.ro" "upperarm_r_fk_cnst_dmm.ro";
connectAttr "arm_02_r_ik_jnt.wm" "arm_02_r_ik_cnst_mm.i[1]";
connectAttr "arm_02_r_ik_srt.pim" "arm_02_r_ik_cnst_mm.i[2]";
connectAttr "arm_02_r_ik_cnst_mm.o" "arm_02_r_ik_cnst_dmm.imat";
connectAttr "arm_02_r_ik_srt.ro" "arm_02_r_ik_cnst_dmm.ro";
connectAttr "lowerarm_r_fk_ctrl.wm" "lowerarm_r_fk_cnst_mm.i[1]";
connectAttr "arm_02_r_fk_srt.pim" "lowerarm_r_fk_cnst_mm.i[2]";
connectAttr "lowerarm_r_fk_cnst_mm.o" "lowerarm_r_fk_cnst_dmm.imat";
connectAttr "arm_02_r_fk_srt.ro" "lowerarm_r_fk_cnst_dmm.ro";
connectAttr "arm_03_r_ik_jnt.wm" "arm_03_r_ik_cnst_mm.i[1]";
connectAttr "arm_03_r_ik_srt.pim" "arm_03_r_ik_cnst_mm.i[2]";
connectAttr "arm_03_r_ik_cnst_mm.o" "arm_03_r_ik_cnst_dmm.imat";
connectAttr "arm_03_r_ik_srt.ro" "arm_03_r_ik_cnst_dmm.ro";
connectAttr "wrist_r_fk_srt.wm" "wrist_r_fk_cnst_mm.i[1]";
connectAttr "arm_03_r_fk_srt.pim" "wrist_r_fk_cnst_mm.i[2]";
connectAttr "wrist_r_fk_cnst_mm.o" "wrist_r_fk_cnst_dmm.imat";
connectAttr "arm_03_r_fk_srt.ro" "wrist_r_fk_cnst_dmm.ro";
connectAttr "upperarm_r_fk_ctrl.iog" "arm_r_module_controls.dsm" -na;
connectAttr "lowerarm_r_fk_ctrl.iog" "arm_r_module_controls.dsm" -na;
connectAttr "arm_r_pv_ik_ctrl.iog" "arm_r_module_controls.dsm" -na;
connectAttr "arm_r_fk_controls.msg" "arm_r_module_controls.dnsm" -na;
connectAttr "upperarm_l_fk_ctrl.clavicle_translate" "upperarm_l_fk_ctrl_space_translate_blm.tgt[0].wgt"
		;
connectAttr "upperarm_l_fk_ctrl_clavicle_space.m" "upperarm_l_fk_ctrl_space_translate_blm.tgt[0].tmat"
		;
connectAttr "upperarm_l_fk_ctrl.body_translate" "upperarm_l_fk_ctrl_space_translate_blm.tgt[1].wgt"
		;
connectAttr "upperarm_l_fk_ctrl_body_space.m" "upperarm_l_fk_ctrl_space_translate_blm.tgt[1].tmat"
		;
connectAttr "upperarm_l_fk_ctrl.global_translate" "upperarm_l_fk_ctrl_space_translate_blm.tgt[2].wgt"
		;
connectAttr "upperarm_l_fk_ctrl_global_space.m" "upperarm_l_fk_ctrl_space_translate_blm.tgt[2].tmat"
		;
connectAttr "upperarm_l_fk_ctrl.clavicle_rotate" "upperarm_l_fk_ctrl_space_rotate_blm.tgt[0].wgt"
		;
connectAttr "upperarm_l_fk_ctrl_clavicle_space.m" "upperarm_l_fk_ctrl_space_rotate_blm.tgt[0].tmat"
		;
connectAttr "upperarm_l_fk_ctrl.body_rotate" "upperarm_l_fk_ctrl_space_rotate_blm.tgt[1].wgt"
		;
connectAttr "upperarm_l_fk_ctrl_body_space.m" "upperarm_l_fk_ctrl_space_rotate_blm.tgt[1].tmat"
		;
connectAttr "upperarm_l_fk_ctrl.global_rotate" "upperarm_l_fk_ctrl_space_rotate_blm.tgt[2].wgt"
		;
connectAttr "upperarm_l_fk_ctrl_global_space.m" "upperarm_l_fk_ctrl_space_rotate_blm.tgt[2].tmat"
		;
connectAttr "upperarm_l_fk_ctrl_space_translate_blm.omat" "upperarm_l_fk_ctrl_space_translate_dmm.imat"
		;
connectAttr "upperarm_l_fk_ctrl_space_rotate_blm.omat" "upperarm_l_fk_ctrl_space_rotate_dmm.imat"
		;
connectAttr "clavicle_l_ctrl.wm" "clavicle_l_cnst_mm.i[1]";
connectAttr "upperarm_l_fk_ctrl_clavicle_space.pim" "clavicle_l_cnst_mm.i[2]";
connectAttr "clavicle_l_cnst_mm.o" "clavicle_l_cnst_dmm.imat";
connectAttr "upperarm_l_fk_ctrl_clavicle_space.ro" "clavicle_l_cnst_dmm.ro";
connectAttr "body_ctrl.wm" "body_cnst_mm6.i[1]";
connectAttr "upperarm_l_fk_ctrl_body_space.pim" "body_cnst_mm6.i[2]";
connectAttr "body_cnst_mm6.o" "body_cnst_dmm6.imat";
connectAttr "upperarm_l_fk_ctrl_body_space.ro" "body_cnst_dmm6.ro";
connectAttr "main_space.wm" "main_cnst_mm6.i[1]";
connectAttr "upperarm_l_fk_ctrl_global_space.pim" "main_cnst_mm6.i[2]";
connectAttr "main_cnst_mm6.o" "main_cnst_dmm6.imat";
connectAttr "upperarm_l_fk_ctrl_global_space.ro" "main_cnst_dmm6.ro";
connectAttr "clavicle_l_ctrl.wm" "clavicle_l_cnst_mm1.i[1]";
connectAttr "upperarm_l_fk_ctrl_zero.pim" "clavicle_l_cnst_mm1.i[2]";
connectAttr "clavicle_l_cnst_mm1.o" "clavicle_l_cnst_dmm1.imat";
connectAttr "upperarm_l_fk_ctrl_zero.ro" "clavicle_l_cnst_dmm1.ro";
connectAttr "upperarm_l_fk_ctrl.length" "lowerarm_l_fk_ctrl_fk_length_mdv.i2x";
connectAttr "upperarm_l_fk_ctrl.length" "lowerarm_l_fk_ctrl_fk_length_mdv.i2y";
connectAttr "upperarm_l_fk_ctrl.length" "lowerarm_l_fk_ctrl_fk_length_mdv.i2z";
connectAttr "lowerarm_l_fk_ctrl.length" "wrist_l_fk_srt_fk_length_mdv.i2x";
connectAttr "lowerarm_l_fk_ctrl.length" "wrist_l_fk_srt_fk_length_mdv.i2y";
connectAttr "lowerarm_l_fk_ctrl.length" "wrist_l_fk_srt_fk_length_mdv.i2z";
connectAttr "upperarm_l_fk_ctrl.iog" "arm_l_fk_controls.dsm" -na;
connectAttr "lowerarm_l_fk_ctrl.iog" "arm_l_fk_controls.dsm" -na;
connectAttr "hand_01_l_ik_srt.wm" "hand_01_l_ik_cnst_mm.i[1]";
connectAttr "wrist_l_ik_srt_zero.pim" "hand_01_l_ik_cnst_mm.i[2]";
connectAttr "hand_01_l_ik_cnst_mm.o" "hand_01_l_ik_cnst_dmm.imat";
connectAttr "wrist_l_ik_srt_zero.ro" "hand_01_l_ik_cnst_dmm.ro";
connectAttr "arm_l_pv_ik_ctrl.clavicle" "arm_l_pv_ik_ctrl_space_blm.tgt[0].wgt";
connectAttr "arm_l_pv_ik_ctrl_clavicle_space.m" "arm_l_pv_ik_ctrl_space_blm.tgt[0].tmat"
		;
connectAttr "arm_l_pv_ik_ctrl.body" "arm_l_pv_ik_ctrl_space_blm.tgt[1].wgt";
connectAttr "arm_l_pv_ik_ctrl_body_space.m" "arm_l_pv_ik_ctrl_space_blm.tgt[1].tmat"
		;
connectAttr "arm_l_pv_ik_ctrl.global" "arm_l_pv_ik_ctrl_space_blm.tgt[2].wgt";
connectAttr "arm_l_pv_ik_ctrl_global_space.m" "arm_l_pv_ik_ctrl_space_blm.tgt[2].tmat"
		;
connectAttr "arm_l_pv_ik_ctrl.hand" "arm_l_pv_ik_ctrl_space_blm.tgt[3].wgt";
connectAttr "arm_l_pv_ik_ctrl_hand_space.m" "arm_l_pv_ik_ctrl_space_blm.tgt[3].tmat"
		;
connectAttr "arm_l_pv_ik_ctrl_space_blm.omat" "arm_l_pv_ik_ctrl_space_dmm.imat";
connectAttr "clavicle_l_ctrl.wm" "clavicle_l_cnst_mm2.i[1]";
connectAttr "arm_l_pv_ik_ctrl_clavicle_space.pim" "clavicle_l_cnst_mm2.i[2]";
connectAttr "clavicle_l_cnst_mm2.o" "clavicle_l_cnst_dmm2.imat";
connectAttr "arm_l_pv_ik_ctrl_clavicle_space.ro" "clavicle_l_cnst_dmm2.ro";
connectAttr "body_ctrl.wm" "body_cnst_mm7.i[1]";
connectAttr "arm_l_pv_ik_ctrl_body_space.pim" "body_cnst_mm7.i[2]";
connectAttr "body_cnst_mm7.o" "body_cnst_dmm7.imat";
connectAttr "arm_l_pv_ik_ctrl_body_space.ro" "body_cnst_dmm7.ro";
connectAttr "main_space.wm" "main_cnst_mm7.i[1]";
connectAttr "arm_l_pv_ik_ctrl_global_space.pim" "main_cnst_mm7.i[2]";
connectAttr "main_cnst_mm7.o" "main_cnst_dmm7.imat";
connectAttr "arm_l_pv_ik_ctrl_global_space.ro" "main_cnst_dmm7.ro";
connectAttr "hand_01_l_ik_srt.wm" "hand_01_l_ik_cnst_mm1.i[1]";
connectAttr "arm_l_pv_ik_ctrl_hand_space.pim" "hand_01_l_ik_cnst_mm1.i[2]";
connectAttr "hand_01_l_ik_cnst_mm1.o" "hand_01_l_ik_cnst_dmm1.imat";
connectAttr "arm_l_pv_ik_ctrl_hand_space.ro" "hand_01_l_ik_cnst_dmm1.ro";
connectAttr "clavicle_l_ctrl.wm" "clavicle_l_cnst_mm3.i[1]";
connectAttr "arm_01_l_ik_jnt.pim" "clavicle_l_cnst_mm3.i[2]";
connectAttr "clavicle_l_cnst_mm3.o" "clavicle_l_cnst_dmm3.imat";
connectAttr "clavicle_l_cnst_mm3.o" "clavicle_l_jo_cnst_mm.i[0]";
connectAttr "clavicle_l_jo_cnst_mm.o" "clavicle_l_jo_cnst_dmm.imat";
connectAttr "arm_01_l_ik_jnt.ro" "clavicle_l_jo_cnst_dmm.ro";
connectAttr "arm_03_l_ik_stretch_end_srt.wm" "arm_01_l_ik_stretch_mm.i[0]";
connectAttr "arm_01_l_ik_stretch_srt.wim" "arm_01_l_ik_stretch_mm.i[1]";
connectAttr "arm_01_l_ik_stretch_mm.o" "arm_01_l_ik_stretch_dmm.imat";
connectAttr "arm_01_l_ik_stretch_dmm.ot" "arm_01_l_ik_stretch_dist.p1";
connectAttr "arm_02_l_ik_stretch_length_mdl.o" "arm_01_l_ik_stretch_length_pma.i1[0]"
		;
connectAttr "arm_03_l_ik_stretch_length_mdl.o" "arm_01_l_ik_stretch_length_pma.i1[1]"
		;
connectAttr "arm_l_pv_ik_ctrl.upperLength" "arm_02_l_ik_stretch_length_mdl.i2";
connectAttr "arm_l_pv_ik_ctrl.lowerLength" "arm_03_l_ik_stretch_length_mdl.i2";
connectAttr "arm_01_l_ik_stretch_dist.d" "arm_01_l_ik_stretch_ratio_mdv.i1x";
connectAttr "arm_01_l_ik_stretch_length_pma.o1" "arm_01_l_ik_stretch_ratio_mdv.i2x"
		;
connectAttr "arm_01_l_ik_stretch_ratio_mdv.ox" "arm_01_l_ik_stretch_ratio_cnd.ft"
		;
connectAttr "arm_01_l_ik_stretch_ratio_mdv.ox" "arm_01_l_ik_stretch_ratio_cnd.ctr"
		;
connectAttr "arm_01_l_ik_stretch_ratio_cnd.ocr" "arm_01_l_ik_stretch_factor_bla.i[1]"
		;
connectAttr "arm_l_pv_ik_ctrl.stretch" "arm_01_l_ik_stretch_factor_bla.ab";
connectAttr "arm_01_l_ik_stretch_factor_bla.o" "arm_02_l_ik_stretch_scale_mdl.i1"
		;
connectAttr "arm_l_pv_ik_ctrl.upperLength" "arm_02_l_ik_stretch_scale_mdl.i2";
connectAttr "arm_02_l_ik_stretch_scale_mdl.o" "arm_02_l_ik_stretch_translate_mdv.i2x"
		;
connectAttr "arm_02_l_ik_stretch_scale_mdl.o" "arm_02_l_ik_stretch_translate_mdv.i2y"
		;
connectAttr "arm_02_l_ik_stretch_scale_mdl.o" "arm_02_l_ik_stretch_translate_mdv.i2z"
		;
connectAttr "arm_01_l_ik_stretch_factor_bla.o" "arm_03_l_ik_stretch_scale_mdl.i1"
		;
connectAttr "arm_l_pv_ik_ctrl.lowerLength" "arm_03_l_ik_stretch_scale_mdl.i2";
connectAttr "arm_03_l_ik_stretch_scale_mdl.o" "arm_03_l_ik_stretch_translate_mdv.i2x"
		;
connectAttr "arm_03_l_ik_stretch_scale_mdl.o" "arm_03_l_ik_stretch_translate_mdv.i2y"
		;
connectAttr "arm_03_l_ik_stretch_scale_mdl.o" "arm_03_l_ik_stretch_translate_mdv.i2z"
		;
connectAttr "arm_01_l_fk_srt.m" "arm_01_l_ikfk_ikfk_tmp_blm.imat";
connectAttr "arm_01_l_ik_srt.m" "arm_01_l_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.l_arm" "arm_01_l_ikfk_ikfk_tmp_blm.env";
connectAttr "arm_01_l_ikfk_ikfk_tmp_blm.omat" "arm_01_l_ikfk_dmm.imat";
connectAttr "arm_02_l_fk_srt.m" "arm_02_l_ikfk_ikfk_tmp_blm.imat";
connectAttr "arm_02_l_ik_srt.m" "arm_02_l_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.l_arm" "arm_02_l_ikfk_ikfk_tmp_blm.env";
connectAttr "arm_02_l_ikfk_ikfk_tmp_blm.omat" "arm_02_l_ikfk_dmm.imat";
connectAttr "arm_03_l_fk_srt.m" "arm_03_l_ikfk_ikfk_tmp_blm.imat";
connectAttr "arm_03_l_ik_srt.m" "arm_03_l_ikfk_ikfk_tmp_blm.tgt[0].tmat";
connectAttr "global_ctrl.l_arm" "arm_03_l_ikfk_ikfk_tmp_blm.env";
connectAttr "arm_03_l_ikfk_ikfk_tmp_blm.omat" "arm_03_l_ikfk_dmm.imat";
connectAttr "arm_01_l_ik_jnt.wm" "arm_01_l_ik_cnst_mm.i[1]";
connectAttr "arm_01_l_ik_srt.pim" "arm_01_l_ik_cnst_mm.i[2]";
connectAttr "arm_01_l_ik_cnst_mm.o" "arm_01_l_ik_cnst_dmm.imat";
connectAttr "arm_01_l_ik_srt.ro" "arm_01_l_ik_cnst_dmm.ro";
connectAttr "upperarm_l_fk_ctrl.wm" "upperarm_l_fk_cnst_mm.i[1]";
connectAttr "arm_01_l_fk_srt.pim" "upperarm_l_fk_cnst_mm.i[2]";
connectAttr "upperarm_l_fk_cnst_mm.o" "upperarm_l_fk_cnst_dmm.imat";
connectAttr "arm_01_l_fk_srt.ro" "upperarm_l_fk_cnst_dmm.ro";
connectAttr "arm_02_l_ik_jnt.wm" "arm_02_l_ik_cnst_mm.i[1]";
connectAttr "arm_02_l_ik_srt.pim" "arm_02_l_ik_cnst_mm.i[2]";
connectAttr "arm_02_l_ik_cnst_mm.o" "arm_02_l_ik_cnst_dmm.imat";
connectAttr "arm_02_l_ik_srt.ro" "arm_02_l_ik_cnst_dmm.ro";
connectAttr "lowerarm_l_fk_ctrl.wm" "lowerarm_l_fk_cnst_mm.i[1]";
connectAttr "arm_02_l_fk_srt.pim" "lowerarm_l_fk_cnst_mm.i[2]";
connectAttr "lowerarm_l_fk_cnst_mm.o" "lowerarm_l_fk_cnst_dmm.imat";
connectAttr "arm_02_l_fk_srt.ro" "lowerarm_l_fk_cnst_dmm.ro";
connectAttr "arm_03_l_ik_jnt.wm" "arm_03_l_ik_cnst_mm.i[1]";
connectAttr "arm_03_l_ik_srt.pim" "arm_03_l_ik_cnst_mm.i[2]";
connectAttr "arm_03_l_ik_cnst_mm.o" "arm_03_l_ik_cnst_dmm.imat";
connectAttr "arm_03_l_ik_srt.ro" "arm_03_l_ik_cnst_dmm.ro";
connectAttr "wrist_l_fk_srt.wm" "wrist_l_fk_cnst_mm.i[1]";
connectAttr "arm_03_l_fk_srt.pim" "wrist_l_fk_cnst_mm.i[2]";
connectAttr "wrist_l_fk_cnst_mm.o" "wrist_l_fk_cnst_dmm.imat";
connectAttr "arm_03_l_fk_srt.ro" "wrist_l_fk_cnst_dmm.ro";
connectAttr "upperarm_l_fk_ctrl.iog" "arm_l_module_controls.dsm" -na;
connectAttr "lowerarm_l_fk_ctrl.iog" "arm_l_module_controls.dsm" -na;
connectAttr "arm_l_pv_ik_ctrl.iog" "arm_l_module_controls.dsm" -na;
connectAttr "arm_l_fk_controls.msg" "arm_l_module_controls.dnsm" -na;
connectAttr "defaultRenderLayer.msg" ":defaultRenderingList1.r" -na;
connectAttr "ikRPsolver.msg" ":ikSystem.sol" -na;
// End of limb_guides_example.ma
