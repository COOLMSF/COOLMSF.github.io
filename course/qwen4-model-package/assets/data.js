window.QWEN4_FACTS = {
  "meta": {
    "title": "Qwen4 模型包解剖课",
    "subtitle": "从 ModelScope 文件树到 GDN + QSA + MoE 的一次完整加载",
    "model_id": "Qwen/Qwen4-35B-A3B",
    "model_revision": "be841953a262e728c8cee0ce171d052a070ad512",
    "generated_at": "2026-12-16T03:24:13.038689+00:00",
    "method": "在线固定版本读取；AST/JSON 脚本生成；未下载权重、未克隆仓库",
    "baselines": {
      "modelscope": {
        "repo": "modelscope/modelscope",
        "version": "v1.40.3",
        "commit": "53525f503f795e6d7d941b42c075b48824b497d9"
      },
      "modelscope_hub": {
        "repo": "modelscope/modelscope_hub",
        "version": "v0.7.3",
        "commit": "e14ebbd785c2862198a05120821b948ff1d086de"
      },
      "transformers": {
        "repo": "huggingface/transformers",
        "version": "v5.27.1",
        "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
      },
      "safetensors": {
        "repo": "safetensors/safetensors",
        "version": "v0.8.0",
        "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6"
      }
    },
    "reader": "会 C 与 Linux 命令行，但未接触过模型仓库格式、Transformers 自动加载、MoE、混合注意力与多模态 Processor 的读者",
    "selection_criteria": "影响大=改变结构、资源或正确性；常调=下载/生成时经常覆盖；易误解=库默认与仓库实际不同、名称相似或逻辑/物理边界易混淆。"
  },
  "summary": {
    "file_count": 55,
    "weight_file_count": 33,
    "physical_weight_bytes": 113646722552,
    "physical_weight_gb": 113.647,
    "physical_weight_gib": 105.842,
    "index_total_size": 113646523896,
    "index_total_gb": 113.647,
    "tensor_count": 1466,
    "ngram_logical_shards": 128,
    "mtp_tensors": 31,
    "visual_tensors": 333,
    "linear_layers": 30,
    "qsa_layers": 10,
    "ple_layers": [
      2
    ],
    "index_header_overhead_bytes": 198656
  },
  "files": [
    {
      "path": ".gitattributes",
      "size": 2280,
      "sha256": "d5fcbf757df88af09e1a027001d66bc472471914c28546ec11aee3dda78419ec",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "仓库元数据",
      "purpose": "Git/LFS 与文本属性",
      "reader": "Git 客户端",
      "risk": "不是模型结构配置",
      "cite": "model_files_api"
    },
    {
      "path": "LICENSE",
      "size": 11343,
      "sha256": "50cbab8a892c5f2993b8c7351a99182507472def3b1374558308605d99b86b32",
      "revision": "c5222006d9704967716d5f6a47147e38ee729dbc",
      "is_lfs": false,
      "category": "许可",
      "purpose": "Apache-2.0 许可文本",
      "reader": "读者/法务",
      "risk": "权重可用不等于可省略许可证义务",
      "cite": "model_files_api"
    },
    {
      "path": "README-tokenizer.md",
      "size": 7215,
      "sha256": "556377c2ae5fc9fc68c211b11297a9faed48f6244857027046831aeb8b7bc3da",
      "revision": "94e983847cec6d43f1712e7a761b907230aeca1c",
      "is_lfs": false,
      "category": "文档",
      "purpose": "参考分词协议、Processor 和兼容模式说明",
      "reader": "读者/运维",
      "risk": "兼容模式不是 bit-level 等价",
      "cite": "model_card_tokenizer"
    },
    {
      "path": "README.md",
      "size": 16181,
      "sha256": "eed00fb5a379276532f6441312e56ef0d80d1c51d429e72a1438cec40048db42",
      "revision": "be841953a262e728c8cee0ce171d052a070ad512",
      "is_lfs": false,
      "category": "文档",
      "purpose": "模型卡、架构参数、部署与采样建议",
      "reader": "读者/运维",
      "risk": "建议采样值与 generation_config 默认值不是同一概念",
      "cite": "model_card_overview"
    },
    {
      "path": "config.json",
      "size": 3831,
      "sha256": "14f1a7430d1af641c545ad54bff3c0541994dc5a8061cd58245ff6f484a0b1ba",
      "revision": "ad01844c421afbaa32816446f77beda9fd6c92d6",
      "is_lfs": false,
      "category": "模型结构",
      "purpose": "多模态顶层配置 + text_config + vision_config",
      "reader": "AutoConfig.from_pretrained",
      "risk": "库类默认值会被这里的显式值覆盖",
      "cite": "auto_config"
    },
    {
      "path": "configuration.json",
      "size": 29,
      "sha256": "8fa209ef18ac53dea0c47cf8d6f4e92c907565a4971bee413c1772e314a251fa",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "平台元数据",
      "purpose": "本样本只声明 task=image-text-to-text",
      "reader": "ModelScope 平台元数据；不是 AutoConfig 的 CONFIG_NAME",
      "risk": "不要与 config.json 混用",
      "cite": "model_configuration"
    },
    {
      "path": "encoding_qwen4.py",
      "size": 31931,
      "sha256": "eb8360a87317b04d53d219b6fdad84424c97af352f7787ede0148855c4cb439b",
      "revision": "dcafe12b02f790cdec499476e9086314399647f8",
      "is_lfs": false,
      "category": "参考分词",
      "purpose": "消息编码、控制 token 与解析协议",
      "reader": "tokenization_qwen4 调用",
      "risk": "协议逻辑不是权重",
      "cite": "custom_encoding"
    },
    {
      "path": "generation_config.json",
      "size": 201,
      "sha256": "fd7aeda4b1c5c23c80381ab32a06bde66a1da9a0266a3ae75eff7395c83a09fc",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "生成默认",
      "purpose": "采样与停止 token 的仓库默认值",
      "reader": "GenerationConfig.from_pretrained / generate",
      "risk": "请求或 generate 参数仍可覆盖",
      "cite": "generation_from"
    },
    {
      "path": "model-00001-of-00033.safetensors",
      "size": 3840087952,
      "sha256": "8c92922add67a7155277f19a690a2c55714d8076cacfee9d773be4a81c1d8980",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00002-of-00033.safetensors",
      "size": 3840087968,
      "sha256": "d2a8ff40a2b7c3b35748dea244a2ccd6e39a8cb7a9fffa27d5bf7e1afd40fefb",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00003-of-00033.safetensors",
      "size": 3840087968,
      "sha256": "cfd22a6460b68b546f030d45ec2b3aadb8533ec7bf892ec7465f5fb17eaebe71",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00004-of-00033.safetensors",
      "size": 3840087968,
      "sha256": "04315039a4bf4e8db8015ea58252997982064e70ff1c05de0f8b012d99e3b1be",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00005-of-00033.safetensors",
      "size": 3840087968,
      "sha256": "41d12065433d708ff932f6afab0023fdf7a11cb739ed48cafd683614f583a044",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00006-of-00033.safetensors",
      "size": 3840087968,
      "sha256": "d1ed925b6c04a25805199b398ddc6b36c13a65fe533a1d5760b98c3e6918fdce",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00007-of-00033.safetensors",
      "size": 3840087968,
      "sha256": "0bd48269eebf069e28e7ae44f1b63313e10a69c2bcfa1319d2240d3a2d892751",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00008-of-00033.safetensors",
      "size": 3840087968,
      "sha256": "c1db7c60efe11de5d13915f2fb76cbaff5377fc10ec1888aaf800c36cb893779",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00009-of-00033.safetensors",
      "size": 3840087976,
      "sha256": "e46d2f21ee3bacce976e531a09bc08b37609e9ed4c4929cf9b973592b9efe640",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00010-of-00033.safetensors",
      "size": 3840087976,
      "sha256": "5351b09ce9de1f430a3c50b90a1b6b6c17eef3b3299d8468ffc378b0908a5017",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00011-of-00033.safetensors",
      "size": 3657863056,
      "sha256": "fffcdb3f48d07ba205a2c268e33de09fdbe8e6f84134a84f61c2f24bba984e81",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00012-of-00033.safetensors",
      "size": 3758097088,
      "sha256": "40d540e2978e05d088f83514012da5d0af293fc93bfb6805922915eddc41bbfd",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00013-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "9f0e53b093e383e5094d78776288912ddd6f22cb455ae11911167e207d6f6561",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00014-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "b90ae5dfa42b65d406537bf7325bf66e2458e535271c8988b259ee7705d56cb0",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00015-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "c7981bd332476b6f129b9b06a082b5200792eaa23c78a8f66c45c78b601c93e0",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00016-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "d16bc0f0645b20b3e69b62c9b0ad70464cf4507158da52af3d4a41dbcea16eb6",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00017-of-00033.safetensors",
      "size": 3221291720,
      "sha256": "29ff0d4b9865f8f3eb8f9b880838d694784f2d30e073ce9778db59d221be74bb",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00018-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "a09b09057cdb1621da2715158b94b9f90ba69aec5ca7e2e854fdd0ef7e3bab2a",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00019-of-00033.safetensors",
      "size": 3238003400,
      "sha256": "3aef173e0c7d7d9d57cad34ca7fd8ddf25cd388d954b66584351a1cbe1477ee8",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00020-of-00033.safetensors",
      "size": 3223389032,
      "sha256": "5fe2bf09c2b79565ba1e7ca0b9073696b2c7f640c4fbae14ea764b7e1cfaee29",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00021-of-00033.safetensors",
      "size": 3225420512,
      "sha256": "3ce355340220964cec43e80402abdead97509ced363795275813aa17111f0607",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00022-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "f3c4b078e4cbe7922797294fbabe4a2c9d53c86dce2f1248a7efbbe6e1120e84",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00023-of-00033.safetensors",
      "size": 3221242576,
      "sha256": "87a0ffac7540780cd412f98ffffd4036b1f944699bd59c8fea445e3f24eac4a4",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00024-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "47f2123ba0debbacf836e9eba9c14b41455f1ffb9a290e55938900f8436a4285",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00025-of-00033.safetensors",
      "size": 3222274752,
      "sha256": "6431fbd1cc52602fb46e742c2a216522212ed3ba4cebc157a107b0251bcb86be",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00026-of-00033.safetensors",
      "size": 3221226048,
      "sha256": "8c23f517390f25e7c0055f106d3e62617f36a8e8155c4b11564d1ff1713baba8",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00027-of-00033.safetensors",
      "size": 3292529656,
      "sha256": "eaa49b3fea36f5f95493041e681e93bb87b593a5e96d64a852cc7200bb0c2f3a",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00028-of-00033.safetensors",
      "size": 3223323344,
      "sha256": "bc0b4441e9367b0bac72c40d5dc34ae289237c9bb9890f1c7d5e74f87f655990",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00029-of-00033.safetensors",
      "size": 3221291736,
      "sha256": "52b574aedde474bc0628d10f5ba200cc7940ae6827ca9925ec438ef0fc058e4c",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00030-of-00033.safetensors",
      "size": 3221242576,
      "sha256": "e740b7b0c20952d7b1469da82fe041473f8e5527b93f71781b4c894050ffc865",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00031-of-00033.safetensors",
      "size": 3990681344,
      "sha256": "666d902ca53b8fe0be9053cb79a30337ded64a500432c16094e75c77c9e0f0b3",
      "revision": "3f89f3c485f3e34ba0a0f85c82df437190f9ab3d",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00032-of-00033.safetensors",
      "size": 3983571640,
      "sha256": "38bdaf8a27f15e6d82ae29932db913535edf8cff958e08f18d55a12726930a24",
      "revision": "3f89f3c485f3e34ba0a0f85c82df437190f9ab3d",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model-00033-of-00033.safetensors",
      "size": 1775812056,
      "sha256": "2d1211f241b8887c6b9cd19a67b52e0ddb8d5d23dc33d9fbb9e6dd9e09c1de6e",
      "revision": "3f89f3c485f3e34ba0a0f85c82df437190f9ab3d",
      "is_lfs": true,
      "category": "权重数据",
      "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区",
      "reader": "Transformers 分片加载 + Safetensors",
      "risk": "只改文件名不会改写 index 或张量名",
      "cite": "safe_read_metadata"
    },
    {
      "path": "model.safetensors.index.json",
      "size": 150088,
      "sha256": "0e83dee470bca51ebfd44394ac57cd7136e3ce497660af7c47c171348242e947",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "权重索引",
      "purpose": "weight_map 将逻辑张量名路由到物理分片；metadata 记录总张量字节数",
      "reader": "_get_resolved_checkpoint_files / 分片加载",
      "risk": "它不是权重，也不包含每个张量的 shape/dtype 表",
      "cite": "checkpoint_files"
    },
    {
      "path": "preprocessor_config.json",
      "size": 476,
      "sha256": "87f21cf5bc2c54d3932ae6f9c1a7a7bae4fa08f622a78b92242ff291f1aaad3b",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "多模态处理",
      "purpose": "图像 resize、patch、归一化与图像处理器类型",
      "reader": "AutoProcessor / 图像处理器",
      "risk": "size 是面积约束配置，不是直接固定宽高",
      "cite": "auto_processor"
    },
    {
      "path": "processing_qwen4.py",
      "size": 31336,
      "sha256": "8dc71255f89c3011b1b5ff58fc273b924c758a7cc08b80655a319d41b582bef8",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "多模态处理",
      "purpose": "Qwen4VLProcessor 参考实现",
      "reader": "AutoProcessor 动态模块加载",
      "risk": "可执行 Python，属于信任边界",
      "cite": "auto_processor_remote"
    },
    {
      "path": "processor_config.json",
      "size": 132,
      "sha256": "7d9a7834fe6f1b1510142f99002d51cef1654761976925642f08997b4dc276af",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "多模态处理",
      "purpose": "声明 Qwen4VLProcessor 与 AutoProcessor auto_map",
      "reader": "AutoProcessor.from_pretrained 首先检查 PROCESSOR_NAME",
      "risk": "会进入动态代码分支",
      "cite": "auto_processor_remote"
    },
    {
      "path": "qwen4_detector.py",
      "size": 7781,
      "sha256": "c2d6667ed07497bda43030ad7e5b971d5248dd36a1e95f85fa2d80c8f42c3e05",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "参考分词",
      "purpose": "编码协议辅助检测/解析代码",
      "reader": "encoding_qwen4 调用",
      "risk": "可执行 Python，属于信任边界",
      "cite": "custom_detector"
    },
    {
      "path": "tiktoken.model",
      "size": 4827458,
      "sha256": "0962a705e31bbe4a227efd28017240ad97378a5aeb16ea0fa0b818048dda7315",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "参考分词",
      "purpose": "原始 BPE  ranks 数据；本教程只读取在线元数据，不读取二进制内容",
      "reader": "tokenization_qwen4 / tiktoken",
      "risk": "不是 tokenizer.json",
      "cite": "custom_tokenizer"
    },
    {
      "path": "tokenization_qwen4.py",
      "size": 14415,
      "sha256": "90acaf772ae289794cd66414b96daf338ec5620443393ff81db9bd74d7da799f",
      "revision": "341ade3ca04044240c33310a9996543fe8325b90",
      "is_lfs": false,
      "category": "参考分词",
      "purpose": "Qwen4Tokenizer 的 Transformers 适配层",
      "reader": "AutoTokenizer 动态模块加载",
      "risk": "可执行 Python，属于信任边界",
      "cite": "custom_tokenizer"
    },
    {
      "path": "tokenizer-compat/chat_template.jinja",
      "size": 11670,
      "sha256": "fa5c7fb06ab489f810663114f507c0473460162d89721c3b6b85081a1b65da4f",
      "revision": "b09b3cda534b2150e4d61d165907f7f21bc091b2",
      "is_lfs": false,
      "category": "兼容分词",
      "purpose": "Jinja 对话模板；只保证文本兼容",
      "reader": "apply_chat_template",
      "risk": "与参考分词器的 token IDs 可能不同",
      "cite": "model_card_tokenizer"
    },
    {
      "path": "tokenizer-compat/merges.txt",
      "size": 3600846,
      "sha256": "c816d8f77053cf52c4e3f7eca130460b3f6cc72c1eac31bb0251db38a86a75dd",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "兼容分词",
      "purpose": "BPE 合并规则及优先级",
      "reader": "BPE 构造过程",
      "risk": "与参考分词器的 token IDs 可能不同",
      "cite": "model_card_tokenizer"
    },
    {
      "path": "tokenizer-compat/tokenizer.json",
      "size": 13305274,
      "sha256": "acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "兼容分词",
      "purpose": "TokenizersBackend 的序列化分词器",
      "reader": "AutoTokenizer(subfolder='tokenizer-compat')",
      "risk": "与参考分词器的 token IDs 可能不同",
      "cite": "model_card_tokenizer"
    },
    {
      "path": "tokenizer-compat/tokenizer_config.json",
      "size": 8292,
      "sha256": "21cbc1e03ec4c0fe7b5c6d6a575000c6cb30839a0149d5eaf7262a05ad4fbb5c",
      "revision": "3f955ec5da338c83c41ed84a3bcfcb25ca86e5a0",
      "is_lfs": false,
      "category": "兼容分词",
      "purpose": "TokenizersBackend 配置、特殊 token、响应模板",
      "reader": "AutoTokenizer(subfolder=...)",
      "risk": "与参考分词器的 token IDs 可能不同",
      "cite": "model_card_tokenizer"
    },
    {
      "path": "tokenizer-compat/vocab.json",
      "size": 6970804,
      "sha256": "af00aa80af1c7596b813f6f4123ffc70791aeafcf903f66dc5506cf8d93b7b42",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": true,
      "category": "兼容分词",
      "purpose": "BPE token→ID 词表",
      "reader": "慢速/兼容分词加载路径",
      "risk": "与参考分词器的 token IDs 可能不同",
      "cite": "model_card_tokenizer"
    },
    {
      "path": "tokenizer_config.json",
      "size": 7334,
      "sha256": "905ca410d792e6ac350c8b3047f49ea51ab5e9a2e83f054226a68cf458112d15",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "参考分词",
      "purpose": "Qwen4Tokenizer 声明、特殊 token、auto_map",
      "reader": "AutoTokenizer.from_pretrained",
      "risk": "auto_map 指向仓库 Python；需审慎处理 trust_remote_code",
      "cite": "auto_tokenizer"
    },
    {
      "path": "video_preprocessor_config.json",
      "size": 471,
      "sha256": "c84e9c5e79d3d05b7cdd19362a03d9b41cc1cc1af4c41b7ddabe399c1628a85a",
      "revision": "e1afcbda52244ae4d03ce71f34e151c7fb412037",
      "is_lfs": false,
      "category": "多模态处理",
      "purpose": "视频帧处理的尺寸、patch 与视频处理器类型",
      "reader": "AutoProcessor / 视频处理器",
      "risk": "图片与视频的 size 实际值不同",
      "cite": "auto_processor"
    }
  ],
  "parameters": [
    {
      "name": "text_config.num_hidden_layers",
      "scope": "模型结构",
      "library_default": "40",
      "actual": "40",
      "flags": [
        "影响大"
      ],
      "why": "决定 Decoder Layer 数量；本样本 40 层。",
      "mistake": "不能只按名字中的 35B 反推层数。",
      "loc": "configuration_qwen4_moe.py:111 + config.json:85",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.max_position_embeddings",
      "scope": "模型结构",
      "library_default": "32768",
      "actual": "1048576",
      "flags": [
        "影响大",
        "易误解"
      ],
      "why": "位置配置上界；本样本为 1,048,576。",
      "mistake": "库默认 32768 不是本模型实际上限，也不代表任何硬件都能跑百万上下文。",
      "loc": "configuration_qwen4_moe.py:115 + config.json:76",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.num_experts",
      "scope": "模型结构",
      "library_default": "512",
      "actual": "256",
      "flags": [
        "影响大",
        "易误解"
      ],
      "why": "每层路由专家总数；本样本 256。",
      "mistake": "库默认 512 会被仓库覆盖。",
      "loc": "configuration_qwen4_moe.py:132 + config.json:93",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.num_experts_per_tok",
      "scope": "模型结构",
      "library_default": "10",
      "actual": "8",
      "flags": [
        "影响大",
        "常调"
      ],
      "why": "每 token 选择的 routed experts 数；本样本 8，另有 shared expert。",
      "mistake": "8 不包含 shared expert，不能写成总共只激活 8 个。",
      "loc": "configuration_qwen4_moe.py:131 + config.json:94",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.hc_count",
      "scope": "模型结构",
      "library_default": "4",
      "actual": "4",
      "flags": [
        "影响大"
      ],
      "why": "门控残差的分支数；本样本 4。",
      "mistake": "不是 attention head 数。",
      "loc": "configuration_qwen4_moe.py:147 + config.json:15",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.hc_lowrank",
      "scope": "模型结构",
      "library_default": "320",
      "actual": "256",
      "flags": [
        "易误解"
      ],
      "why": "门控残差输入混合器的瓶颈秩；本样本 256。",
      "mistake": "库默认 320 与仓库实际值不同。",
      "loc": "configuration_qwen4_moe.py:148 + config.json:16",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.indexer_budget",
      "scope": "模型结构",
      "library_default": "2048",
      "actual": "2048",
      "flags": [
        "影响大",
        "易误解"
      ],
      "why": "QSA 选择预算；本样本 2048 tokens，配合 compress_ratio=4 得 512 blocks。",
      "mistake": "不是普通 KV cache 长度上限。",
      "loc": "configuration_qwen4_moe.py:162 + config.json:21",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.indexer_compress_ratio",
      "scope": "模型结构",
      "library_default": "4",
      "actual": "4",
      "flags": [
        "影响大"
      ],
      "why": "QSA 每个压缩 block 的连续 key 数。",
      "mistake": "不是量化压缩率。",
      "loc": "configuration_qwen4_moe.py:163 + config.json:22",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.ngram_size",
      "scope": "模型结构",
      "library_default": "3",
      "actual": "3",
      "flags": [
        "易误解"
      ],
      "why": "最大 n-gram 阶数；3 表示 bigram + trigram。",
      "mistake": "不是只查三元组。",
      "loc": "configuration_qwen4_moe.py:152 + config.json:90",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.heads_per_ngram",
      "scope": "模型结构",
      "library_default": "8",
      "actual": "8",
      "flags": [
        "影响大"
      ],
      "why": "每个 n-gram 阶数的独立 hash heads 数。",
      "mistake": "与 self-attention heads 不是一回事。",
      "loc": "configuration_qwen4_moe.py:153 + config.json:18",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.ngram_vocab_size_base",
      "scope": "模型结构",
      "library_default": "20000000",
      "actual": "10000000",
      "flags": [
        "影响大",
        "易误解"
      ],
      "why": "派生各 hash head 质数词表的基数；本样本 10,000,000。",
      "mistake": "库默认 20,000,000，且最终每 head 大小还要经质数与 padding 计算。",
      "loc": "configuration_qwen4_moe.py:154 + config.json:91",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.split_ngram_parts",
      "scope": "模型结构",
      "library_default": "512",
      "actual": "128",
      "flags": [
        "易误解"
      ],
      "why": "每个 PLE N-gram embedding 在 checkpoint 中的逻辑 shard 数。",
      "mistake": "128 个逻辑张量不等于 128 个物理文件。",
      "loc": "configuration_qwen4_moe.py:157 + config.json:120",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.ple_layer_ids",
      "scope": "模型结构",
      "library_default": "null",
      "actual": "[2]",
      "flags": [
        "易误解"
      ],
      "why": "使用 PLE 的 1-based Decoder Layer 列表；本样本只有第 2 层。",
      "mistake": "不是 0-based Python 下标。",
      "loc": "configuration_qwen4_moe.py:149 + config.json:103",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "text_config.mtp_num_hidden_layers",
      "scope": "模型结构",
      "library_default": "\"未在源码中确认\"",
      "actual": "1",
      "flags": [
        "易误解"
      ],
      "why": "旧配置键，经 __post_init__ 映射到 num_mtp_layers。",
      "mistake": "新类字段名与仓库旧键不同。",
      "loc": "configuration_qwen4_moe.py:30 + config.json:88",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/config.json"
    },
    {
      "name": "do_sample",
      "scope": "生成默认",
      "library_default": "false",
      "actual": "true",
      "flags": [
        "常调"
      ],
      "why": "仓库级 generate 默认；调用方显式参数优先。库列展示 v5.27.1 的生成循环回退值。",
      "mistake": "v5.27.1 未显式设置的字段先为 None，再在生成阶段应用回退默认；官方推荐值也不等于仓库 JSON 默认值。",
      "loc": "generation/configuration_utils.py:607 + generation_config.json:3",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L607"
    },
    {
      "name": "temperature",
      "scope": "生成默认",
      "library_default": "1.0",
      "actual": "1.0",
      "flags": [
        "常调"
      ],
      "why": "仓库级 generate 默认；调用方显式参数优先。库列展示 v5.27.1 的生成循环回退值。",
      "mistake": "v5.27.1 未显式设置的字段先为 None，再在生成阶段应用回退默认；官方推荐值也不等于仓库 JSON 默认值。",
      "loc": "generation/configuration_utils.py:607 + generation_config.json:9",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L607"
    },
    {
      "name": "top_p",
      "scope": "生成默认",
      "library_default": "1.0",
      "actual": "0.95",
      "flags": [
        "常调"
      ],
      "why": "仓库级 generate 默认；调用方显式参数优先。库列展示 v5.27.1 的生成循环回退值。",
      "mistake": "v5.27.1 未显式设置的字段先为 None，再在生成阶段应用回退默认；官方推荐值也不等于仓库 JSON 默认值。",
      "loc": "generation/configuration_utils.py:607 + generation_config.json:11",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L607"
    },
    {
      "name": "top_k",
      "scope": "生成默认",
      "library_default": "50",
      "actual": "20",
      "flags": [
        "常调"
      ],
      "why": "仓库级 generate 默认；调用方显式参数优先。库列展示 v5.27.1 的生成循环回退值。",
      "mistake": "v5.27.1 未显式设置的字段先为 None，再在生成阶段应用回退默认；官方推荐值也不等于仓库 JSON 默认值。",
      "loc": "generation/configuration_utils.py:607 + generation_config.json:10",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L607"
    },
    {
      "name": "eos_token_id",
      "scope": "生成默认",
      "library_default": "null",
      "actual": "[248046,248044]",
      "flags": [
        "影响大",
        "易误解"
      ],
      "why": "仓库级 generate 默认；调用方显式参数优先。库列展示 v5.27.1 的生成循环回退值。",
      "mistake": "v5.27.1 未显式设置的字段先为 None，再在生成阶段应用回退默认；官方推荐值也不等于仓库 JSON 默认值。",
      "loc": "generation/configuration_utils.py:607 + generation_config.json:4",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L607"
    },
    {
      "name": "pad_token_id",
      "scope": "生成默认",
      "library_default": "null",
      "actual": "248044",
      "flags": [
        "影响大",
        "易误解"
      ],
      "why": "仓库级 generate 默认；调用方显式参数优先。库列展示 v5.27.1 的生成循环回退值。",
      "mistake": "v5.27.1 未显式设置的字段先为 None，再在生成阶段应用回退默认；官方推荐值也不等于仓库 JSON 默认值。",
      "loc": "generation/configuration_utils.py:607 + generation_config.json:8",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L607"
    },
    {
      "name": "revision",
      "scope": "ModelScope 下载",
      "library_default": "null",
      "actual": "null",
      "flags": [
        "影响大"
      ],
      "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
      "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
      "loc": "modelscope/hub/snapshot_download.py:63",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L63"
    },
    {
      "name": "local_dir",
      "scope": "ModelScope 下载",
      "library_default": "null",
      "actual": "null",
      "flags": [
        "常调"
      ],
      "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
      "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
      "loc": "modelscope/hub/snapshot_download.py:63",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L63"
    },
    {
      "name": "cache_dir",
      "scope": "ModelScope 下载",
      "library_default": "null",
      "actual": "null",
      "flags": [
        "常调"
      ],
      "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
      "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
      "loc": "modelscope/hub/snapshot_download.py:63",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L63"
    },
    {
      "name": "local_files_only",
      "scope": "ModelScope 下载",
      "library_default": "false",
      "actual": "false",
      "flags": [
        "影响大"
      ],
      "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
      "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
      "loc": "modelscope/hub/snapshot_download.py:63",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L63"
    },
    {
      "name": "allow_patterns",
      "scope": "ModelScope 下载",
      "library_default": "null",
      "actual": "null",
      "flags": [
        "常调"
      ],
      "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
      "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
      "loc": "modelscope/hub/snapshot_download.py:63",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L63"
    },
    {
      "name": "ignore_patterns",
      "scope": "ModelScope 下载",
      "library_default": "null",
      "actual": "null",
      "flags": [
        "常调"
      ],
      "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
      "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
      "loc": "modelscope/hub/snapshot_download.py:63",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L63"
    },
    {
      "name": "max_workers",
      "scope": "ModelScope 下载",
      "library_default": "null",
      "actual": "4",
      "flags": [
        "影响大"
      ],
      "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
      "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
      "loc": "modelscope/hub/snapshot_download.py:105",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L105"
    }
  ],
  "recommendations": {
    "thinking": {
      "temperature": 1.0,
      "top_p": 0.95,
      "top_k": 20,
      "min_p": 0.0,
      "presence_penalty": 0.0,
      "repetition_penalty": 1.0
    },
    "non_thinking": {
      "temperature": 0.7,
      "top_p": 0.8,
      "top_k": 20,
      "min_p": 0.0,
      "presence_penalty": 1.5,
      "repetition_penalty": 1.0
    }
  },
  "config_browser": {
    "config.json": {
      "architectures": [
        "Qwen4MoeForConditionalGeneration"
      ],
      "image_token_id": 248056,
      "language_model_only": false,
      "model_type": "qwen4_moe",
      "text_config": {
        "attention_bias": false,
        "attention_dropout": 0.0,
        "bos_token_id": 248044,
        "dtype": "bfloat16",
        "eos_token_id": 248044,
        "full_attention_interval": 4,
        "hc_count": 4,
        "hc_lowrank": 256,
        "head_dim": 256,
        "heads_per_ngram": 8,
        "hidden_act": "silu",
        "hidden_size": 2048,
        "indexer_budget": 2048,
        "indexer_compress_ratio": 4,
        "indexer_head_dim": 128,
        "indexer_kv_heads": 1,
        "indexer_n_heads": 4,
        "initializer_range": 0.02,
        "layer_types": [
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention",
          "linear_attention",
          "linear_attention",
          "linear_attention",
          "full_attention"
        ],
        "linear_conv_kernel_dim": 4,
        "linear_key_head_dim": 128,
        "linear_num_key_heads": 16,
        "linear_num_value_heads": 32,
        "linear_value_head_dim": 128,
        "make_ngram_vocab_size_divisible_by": 512,
        "mamba_ssm_dtype": "float32",
        "max_position_embeddings": 1048576,
        "model_type": "qwen4_moe_text",
        "moe_intermediate_size": 512,
        "mtp": {
          "hybrid": true,
          "layer_types": [
            "full_attention"
          ],
          "mtp_use_hidden_state_from_layer": null,
          "num_hidden_layers": 1,
          "rope_theta": 10000000
        },
        "mtp_num_hidden_layers": 1,
        "mtp_use_dedicated_embeddings": false,
        "ngram_size": 3,
        "ngram_vocab_size_base": 10000000,
        "num_attention_heads": 16,
        "num_experts": 256,
        "num_experts_per_tok": 8,
        "num_hidden_layers": 40,
        "num_key_value_heads": 2,
        "output_gate_type": "sigmoid",
        "output_router_logits": false,
        "pad_token_id": null,
        "partial_rotary_factor": 0.25,
        "ple_conv_kernel_size": 4,
        "ple_embed_dim": 2048,
        "ple_layer_ids": [
          2
        ],
        "rms_norm_eps": 1e-06,
        "rope_parameters": {
          "mrope_interleaved": true,
          "mrope_section": [
            11,
            11,
            10
          ],
          "partial_rotary_factor": 0.25,
          "rope_theta": 10000000,
          "rope_type": "default"
        },
        "router_aux_loss_coef": 0.001,
        "shared_expert_intermediate_size": 512,
        "split_ngram_parts": 128,
        "tie_word_embeddings": false,
        "use_cache": true,
        "vocab_size": 248320
      },
      "tie_word_embeddings": false,
      "transformers_version": "5.26.0.dev0",
      "video_token_id": 248057,
      "vision_config": {
        "deepstack_visual_indexes": [],
        "depth": 27,
        "hidden_act": "gelu_pytorch_tanh",
        "hidden_size": 1152,
        "in_channels": 3,
        "initializer_range": 0.02,
        "intermediate_size": 4304,
        "model_type": "qwen4_moe_vision",
        "num_heads": 16,
        "num_position_embeddings": 2304,
        "out_hidden_size": 2048,
        "patch_size": 16,
        "spatial_merge_size": 2,
        "temporal_patch_size": 2
      },
      "vision_end_token_id": 248054,
      "vision_start_token_id": 248053
    },
    "configuration.json": {
      "task": "image-text-to-text"
    },
    "generation_config.json": {
      "bos_token_id": 248044,
      "do_sample": true,
      "eos_token_id": [
        248046,
        248044
      ],
      "pad_token_id": 248044,
      "temperature": 1.0,
      "top_k": 20,
      "top_p": 0.95
    },
    "preprocessor_config.json": {
      "size": {
        "longest_edge": 16777216,
        "shortest_edge": 65536
      },
      "patch_size": 16,
      "temporal_patch_size": 2,
      "merge_size": 2,
      "image_mean": [
        0.5,
        0.5,
        0.5
      ],
      "image_std": [
        0.5,
        0.5,
        0.5
      ],
      "processor_class": "Qwen4VLProcessor",
      "image_processor_type": "Qwen2VLImageProcessorFast",
      "auto_map": {
        "AutoProcessor": "processing_qwen4.Qwen4VLProcessor"
      }
    },
    "processor_config.json": {
      "processor_class": "Qwen4VLProcessor",
      "auto_map": {
        "AutoProcessor": "processing_qwen4.Qwen4VLProcessor"
      }
    },
    "video_preprocessor_config.json": {
      "size": {
        "longest_edge": 25165824,
        "shortest_edge": 4096
      },
      "patch_size": 16,
      "temporal_patch_size": 2,
      "merge_size": 2,
      "image_mean": [
        0.5,
        0.5,
        0.5
      ],
      "image_std": [
        0.5,
        0.5,
        0.5
      ],
      "processor_class": "Qwen4VLProcessor",
      "video_processor_type": "Qwen3VLVideoProcessor",
      "auto_map": {
        "AutoProcessor": "processing_qwen4.Qwen4VLProcessor"
      }
    },
    "tokenizer_config.json": {
      "add_prefix_space": false,
      "added_tokens_decoder": {
        "248044": {
          "content": "<|endoftext|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248045": {
          "content": "<|im_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248046": {
          "content": "<|im_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248047": {
          "content": "<|object_ref_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248048": {
          "content": "<|object_ref_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248049": {
          "content": "<|box_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248050": {
          "content": "<|box_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248051": {
          "content": "<|quad_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248052": {
          "content": "<|quad_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248053": {
          "content": "<|vision_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248054": {
          "content": "<|vision_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248055": {
          "content": "<|vision_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248056": {
          "content": "<|image_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248057": {
          "content": "<|video_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248058": {
          "content": "<tool_call>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248059": {
          "content": "</tool_call>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248060": {
          "content": "<|fim_prefix|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248061": {
          "content": "<|fim_middle|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248062": {
          "content": "<|fim_suffix|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248063": {
          "content": "<|fim_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248064": {
          "content": "<|repo_name|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248065": {
          "content": "<|file_sep|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248066": {
          "content": "<tool_response>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248067": {
          "content": "</tool_response>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248068": {
          "content": "<think>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248069": {
          "content": "</think>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248070": {
          "content": "<|audio_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248071": {
          "content": "<|audio_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248072": {
          "content": "<tts_pad>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248073": {
          "content": "<tts_text_bos>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248074": {
          "content": "<tts_text_eod>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248075": {
          "content": "<tts_text_bos_single>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248076": {
          "content": "<|audio_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        }
      },
      "additional_special_tokens": [
        "</think>",
        "</tool_call>",
        "</tool_response>",
        "<think>",
        "<tool_call>",
        "<tool_response>",
        "<|box_end|>",
        "<|box_start|>",
        "<|im_end|>",
        "<|im_start|>",
        "<|image_pad|>",
        "<|object_ref_end|>",
        "<|object_ref_start|>",
        "<|quad_end|>",
        "<|quad_start|>",
        "<|video_pad|>",
        "<|vision_end|>",
        "<|vision_pad|>",
        "<|vision_start|>"
      ],
      "bos_token": null,
      "clean_up_tokenization_spaces": false,
      "eos_token": "<|im_end|>",
      "errors": "replace",
      "model_max_length": 1048576,
      "pad_token": "<|endoftext|>",
      "split_special_tokens": false,
      "tokenizer_class": "Qwen4Tokenizer",
      "unk_token": null,
      "add_bos_token": false,
      "pretokenize_regex": "(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\\r\\n\\p{L}\\p{N}]?[\\p{L}\\p{M}]+|\\p{N}| ?[^\\s\\p{L}\\p{M}\\p{N}]+[\\r\\n]*|\\s*[\\r\\n]+|\\s+(?!\\S)|\\s+",
      "extra_special_tokens": {
        "audio_bos_token": "<|audio_start|>",
        "audio_eos_token": "<|audio_end|>",
        "audio_token": "<|audio_pad|>",
        "image_token": "<|image_pad|>",
        "video_token": "<|video_pad|>",
        "vision_bos_token": "<|vision_start|>",
        "vision_eos_token": "<|vision_end|>"
      },
      "auto_map": {
        "AutoTokenizer": [
          "tokenization_qwen4.Qwen4Tokenizer",
          null
        ]
      }
    },
    "tokenizer-compat/tokenizer_config.json": {
      "add_bos_token": false,
      "add_prefix_space": false,
      "added_tokens_decoder": {
        "248044": {
          "content": "<|endoftext|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248045": {
          "content": "<|im_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248046": {
          "content": "<|im_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248047": {
          "content": "<|object_ref_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248048": {
          "content": "<|object_ref_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248049": {
          "content": "<|box_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248050": {
          "content": "<|box_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248051": {
          "content": "<|quad_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248052": {
          "content": "<|quad_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248053": {
          "content": "<|vision_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248054": {
          "content": "<|vision_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248055": {
          "content": "<|vision_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248056": {
          "content": "<|image_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248057": {
          "content": "<|video_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248058": {
          "content": "<tool_call>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248059": {
          "content": "</tool_call>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248060": {
          "content": "<|fim_prefix|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248061": {
          "content": "<|fim_middle|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248062": {
          "content": "<|fim_suffix|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248063": {
          "content": "<|fim_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248064": {
          "content": "<|repo_name|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248065": {
          "content": "<|file_sep|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": false
        },
        "248066": {
          "content": "<tool_response>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248067": {
          "content": "</tool_response>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248068": {
          "content": "<think>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248069": {
          "content": "</think>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248070": {
          "content": "<|audio_start|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248071": {
          "content": "<|audio_end|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248072": {
          "content": "<tts_pad>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248073": {
          "content": "<tts_text_bos>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248074": {
          "content": "<tts_text_eod>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248075": {
          "content": "<tts_text_bos_single>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        },
        "248076": {
          "content": "<|audio_pad|>",
          "lstrip": false,
          "normalized": false,
          "rstrip": false,
          "single_word": false,
          "special": true
        }
      },
      "additional_special_tokens": [
        "</think>",
        "</tool_call>",
        "</tool_response>",
        "<think>",
        "<tool_call>",
        "<tool_response>",
        "<|box_end|>",
        "<|box_start|>",
        "<|im_end|>",
        "<|im_start|>",
        "<|image_pad|>",
        "<|object_ref_end|>",
        "<|object_ref_start|>",
        "<|quad_end|>",
        "<|quad_start|>",
        "<|video_pad|>",
        "<|vision_end|>",
        "<|vision_pad|>",
        "<|vision_start|>"
      ],
      "bos_token": null,
      "clean_up_tokenization_spaces": false,
      "eos_token": "<|im_end|>",
      "errors": "replace",
      "extra_special_tokens": {
        "audio_bos_token": "<|audio_start|>",
        "audio_eos_token": "<|audio_end|>",
        "audio_token": "<|audio_pad|>",
        "image_token": "<|image_pad|>",
        "video_token": "<|video_pad|>",
        "vision_bos_token": "<|vision_start|>",
        "vision_eos_token": "<|vision_end|>"
      },
      "model_input_names": [
        "input_ids",
        "attention_mask"
      ],
      "model_max_length": 1048576,
      "pad_token": "<|endoftext|>",
      "pretokenize_regex": "(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\\r\\n\\p{L}\\p{N}]?[\\p{L}\\p{M}]+|\\p{N}| ?[^\\s\\p{L}\\p{M}\\p{N}]+[\\r\\n]*|\\s*[\\r\\n]+|\\s+(?!\\S)|\\s+",
      "response_template": {
        "defaults": {
          "role": "assistant"
        },
        "start_anchor": "<|im_start|>assistant\n",
        "fields": {
          "reasoning_content": {
            "open": "<think>",
            "close": "</think>",
            "content": "text"
          },
          "tool_calls": {
            "open_pattern": "<tool_call>\\r?\\n<function=(?P<name>.*?)>",
            "close": "</tool_call>",
            "repeats": true,
            "content": "xml-inline",
            "content_args": {
              "tag_pattern": "<parameter=(?P<key>.*?)>\\r?\\n(?P<value>.*?)\\r?\\n</parameter>",
              "value_parser": {
                "name": "text",
                "args": {
                  "strip": false
                }
              }
            },
            "transform": {
              "type": "function",
              "function": {
                "name": "{name}",
                "arguments": "{content}"
              }
            }
          },
          "content": {
            "close_pattern": "<\\|im_end\\|>\\s*",
            "content": "text"
          }
        }
      },
      "split_special_tokens": false,
      "tokenizer_class": "TokenizersBackend",
      "unk_token": null
    }
  },
  "layers": [
    {
      "layer": 1,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 2,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": true
    },
    {
      "layer": 3,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 4,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 5,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 6,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 7,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 8,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 9,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 10,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 11,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 12,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 13,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 14,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 15,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 16,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 17,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 18,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 19,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 20,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 21,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 22,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 23,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 24,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 25,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 26,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 27,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 28,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 29,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 30,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 31,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 32,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 33,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 34,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 35,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 36,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    },
    {
      "layer": 37,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 38,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 39,
      "raw": "linear_attention",
      "effective": "linear_attention",
      "ple": false
    },
    {
      "layer": 40,
      "raw": "full_attention",
      "effective": "indexed_attention",
      "ple": false
    }
  ],
  "tensor_samples": [
    {
      "group": "GDN",
      "tensor": "model.language_model.layers.0.linear_attn.A_log",
      "shard": "model-00033-of-00033.safetensors"
    },
    {
      "group": "QSA",
      "tensor": "model.language_model.layers.3.self_attn.indexer.index_qk_proj.weight",
      "shard": "model-00032-of-00033.safetensors"
    },
    {
      "group": "MoE",
      "tensor": "model.language_model.layers.0.mlp.experts.down_proj",
      "shard": "model-00012-of-00033.safetensors"
    },
    {
      "group": "PLE/N-gram",
      "tensor": "model.language_model.layers.1.ple.conv1d.weight",
      "shard": "model-00033-of-00033.safetensors"
    },
    {
      "group": "Vision",
      "tensor": "model.visual.blocks.0.attn.proj.bias",
      "shard": "model-00033-of-00033.safetensors"
    },
    {
      "group": "MTP",
      "tensor": "mtp.fc_embedding.weight",
      "shard": "model-00032-of-00033.safetensors"
    }
  ],
  "shard_counts": {
    "model-00001-of-00033.safetensors": 12,
    "model-00002-of-00033.safetensors": 12,
    "model-00003-of-00033.safetensors": 12,
    "model-00004-of-00033.safetensors": 12,
    "model-00005-of-00033.safetensors": 12,
    "model-00006-of-00033.safetensors": 12,
    "model-00007-of-00033.safetensors": 12,
    "model-00008-of-00033.safetensors": 12,
    "model-00009-of-00033.safetensors": 12,
    "model-00010-of-00033.safetensors": 12,
    "model-00011-of-00033.safetensors": 18,
    "model-00012-of-00033.safetensors": 5,
    "model-00013-of-00033.safetensors": 4,
    "model-00014-of-00033.safetensors": 4,
    "model-00015-of-00033.safetensors": 4,
    "model-00016-of-00033.safetensors": 4,
    "model-00017-of-00033.safetensors": 5,
    "model-00018-of-00033.safetensors": 4,
    "model-00019-of-00033.safetensors": 5,
    "model-00020-of-00033.safetensors": 6,
    "model-00021-of-00033.safetensors": 5,
    "model-00022-of-00033.safetensors": 4,
    "model-00023-of-00033.safetensors": 5,
    "model-00024-of-00033.safetensors": 4,
    "model-00025-of-00033.safetensors": 5,
    "model-00026-of-00033.safetensors": 4,
    "model-00027-of-00033.safetensors": 7,
    "model-00028-of-00033.safetensors": 5,
    "model-00029-of-00033.safetensors": 5,
    "model-00030-of-00033.safetensors": 5,
    "model-00031-of-00033.safetensors": 174,
    "model-00032-of-00033.safetensors": 447,
    "model-00033-of-00033.safetensors": 617
  },
  "citations": {
    "model_files_api": {
      "kind": "ModelScope API 明确返回",
      "path": "ModelScope API",
      "line": null,
      "symbol": "Data.Files",
      "loc": "ModelScope API:Data.Files",
      "quote": "Revision=be841953a262e728c8cee0ce171d052a070ad512",
      "url": "https://www.modelscope.cn/api/v1/models/Qwen/Qwen4-35B-A3B/repo/files?Revision=be841953a262e728c8cee0ce171d052a070ad512&Root=",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "ms_snapshot": {
      "kind": "源码明确实现",
      "path": "modelscope/hub/snapshot_download.py",
      "line": 63,
      "symbol": "snapshot_download",
      "loc": "modelscope/hub/snapshot_download.py:63",
      "quote": "def snapshot_download(",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L63",
      "commit": "53525f503f795e6d7d941b42c075b48824b497d9"
    },
    "ms_workers": {
      "kind": "源码明确实现",
      "path": "modelscope/hub/snapshot_download.py",
      "line": 105,
      "symbol": "max_workers=max_workers if max_workers is not None else 4",
      "loc": "modelscope/hub/snapshot_download.py:105",
      "quote": "max_workers=max_workers if max_workers is not None else 4,",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L105",
      "commit": "53525f503f795e6d7d941b42c075b48824b497d9"
    },
    "ms_delegates": {
      "kind": "源码明确实现",
      "path": "modelscope/hub/snapshot_download.py",
      "line": 96,
      "symbol": "return _compat_snapshot_download(",
      "loc": "modelscope/hub/snapshot_download.py:96",
      "quote": "return _compat_snapshot_download(",
      "url": "https://github.com/modelscope/modelscope/blob/53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py#L96",
      "commit": "53525f503f795e6d7d941b42c075b48824b497d9"
    },
    "hub_patterns": {
      "kind": "源码明确实现",
      "path": "src/modelscope_hub/compat/snapshot_download.py",
      "line": 78,
      "symbol": "include = _normalize_pattern(allow_patterns)",
      "loc": "src/modelscope_hub/compat/snapshot_download.py:78",
      "quote": "include = _normalize_pattern(allow_patterns) or _normalize_pattern(allow_file_pattern)",
      "url": "https://github.com/modelscope/modelscope_hub/blob/e14ebbd785c2862198a05120821b948ff1d086de/src/modelscope_hub/compat/snapshot_download.py#L78",
      "commit": "e14ebbd785c2862198a05120821b948ff1d086de"
    },
    "hub_download": {
      "kind": "源码明确实现",
      "path": "src/modelscope_hub/compat/snapshot_download.py",
      "line": 124,
      "symbol": "result = api.download_repo(",
      "loc": "src/modelscope_hub/compat/snapshot_download.py:124",
      "quote": "result = api.download_repo(",
      "url": "https://github.com/modelscope/modelscope_hub/blob/e14ebbd785c2862198a05120821b948ff1d086de/src/modelscope_hub/compat/snapshot_download.py#L124",
      "commit": "e14ebbd785c2862198a05120821b948ff1d086de"
    },
    "hub_offline": {
      "kind": "源码明确实现",
      "path": "src/modelscope_hub/compat/snapshot_download.py",
      "line": 233,
      "symbol": "_offline_snapshot",
      "loc": "src/modelscope_hub/compat/snapshot_download.py:233",
      "quote": "def _offline_snapshot(",
      "url": "https://github.com/modelscope/modelscope_hub/blob/e14ebbd785c2862198a05120821b948ff1d086de/src/modelscope_hub/compat/snapshot_download.py#L233",
      "commit": "e14ebbd785c2862198a05120821b948ff1d086de"
    },
    "auto_config": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/auto/configuration_auto.py",
      "line": 313,
      "symbol": "AutoConfig.from_pretrained",
      "loc": "src/transformers/models/auto/configuration_auto.py:313",
      "quote": "def from_pretrained(cls, pretrained_model_name_or_path: str | os.PathLike[str], **kwargs):",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/configuration_auto.py#L313",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "auto_config_dict": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/auto/configuration_auto.py",
      "line": 407,
      "symbol": "config_dict, unused_kwargs = PreTrainedConfig.get_config_dict",
      "loc": "src/transformers/models/auto/configuration_auto.py:407",
      "quote": "config_dict, unused_kwargs = PreTrainedConfig.get_config_dict(pretrained_model_name_or_path, **kwargs)",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/configuration_auto.py#L407",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "auto_config_mapping": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/auto/configuration_auto.py",
      "line": 438,
      "symbol": "config_class = CONFIG_MAPPING[config_dict",
      "loc": "src/transformers/models/auto/configuration_auto.py:438",
      "quote": "config_class = CONFIG_MAPPING[config_dict[\"model_type\"]]",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/configuration_auto.py#L438",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "auto_tokenizer": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/auto/tokenization_auto.py",
      "line": 682,
      "symbol": "AutoTokenizer.from_pretrained",
      "loc": "src/transformers/models/auto/tokenization_auto.py:682",
      "quote": "def from_pretrained(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/tokenization_auto.py#L682",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "auto_processor": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/auto/processing_auto.py",
      "line": 251,
      "symbol": "processor_config_file = cached_file",
      "loc": "src/transformers/models/auto/processing_auto.py:251",
      "quote": "processor_config_file = cached_file(pretrained_model_name_or_path, PROCESSOR_NAME, **cached_file_kwargs)",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/processing_auto.py#L251",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "auto_processor_remote": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/auto/processing_auto.py",
      "line": 344,
      "symbol": "if has_remote_code and trust_remote_code and not explicit_local_code:",
      "loc": "src/transformers/models/auto/processing_auto.py:344",
      "quote": "if has_remote_code and trust_remote_code and not explicit_local_code:",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/processing_auto.py#L344",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "dynamic_module": {
      "kind": "源码明确实现",
      "path": "src/transformers/dynamic_module_utils.py",
      "line": 518,
      "symbol": "get_class_from_dynamic_module",
      "loc": "src/transformers/dynamic_module_utils.py:518",
      "quote": "def get_class_from_dynamic_module(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/dynamic_module_utils.py#L518",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "trust_remote": {
      "kind": "源码明确实现",
      "path": "src/transformers/dynamic_module_utils.py",
      "line": 714,
      "symbol": "resolve_trust_remote_code",
      "loc": "src/transformers/dynamic_module_utils.py:714",
      "quote": "def resolve_trust_remote_code(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/dynamic_module_utils.py#L714",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "model_from": {
      "kind": "源码明确实现",
      "path": "src/transformers/modeling_utils.py",
      "line": 3953,
      "symbol": "PreTrainedModel.from_pretrained",
      "loc": "src/transformers/modeling_utils.py:3953",
      "quote": "def from_pretrained(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/modeling_utils.py#L3953",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "checkpoint_files": {
      "kind": "源码明确实现",
      "path": "src/transformers/modeling_utils.py",
      "line": 534,
      "symbol": "_get_resolved_checkpoint_files",
      "loc": "src/transformers/modeling_utils.py:534",
      "quote": "def _get_resolved_checkpoint_files(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/modeling_utils.py#L534",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "load_state": {
      "kind": "源码明确实现",
      "path": "src/transformers/modeling_utils.py",
      "line": 318,
      "symbol": "load_state_dict",
      "loc": "src/transformers/modeling_utils.py:318",
      "quote": "def load_state_dict(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/modeling_utils.py#L318",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "generation_from": {
      "kind": "源码明确实现",
      "path": "src/transformers/generation/configuration_utils.py",
      "line": 958,
      "symbol": "GenerationConfig.from_pretrained",
      "loc": "src/transformers/generation/configuration_utils.py:958",
      "quote": "def from_pretrained(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L958",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "generation_fallback": {
      "kind": "源码明确实现",
      "path": "src/transformers/generation/configuration_utils.py",
      "line": 607,
      "symbol": "GenerationConfig._get_default_generation_params",
      "loc": "src/transformers/generation/configuration_utils.py:607",
      "quote": "def _get_default_generation_params() -> dict[str, Any]:",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py#L607",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "generate": {
      "kind": "源码明确实现",
      "path": "src/transformers/generation/utils.py",
      "line": 2584,
      "symbol": "GenerationMixin.generate",
      "loc": "src/transformers/generation/utils.py:2584",
      "quote": "def generate(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/utils.py#L2584",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "full_attention_norm": {
      "kind": "源码明确实现/文档注释",
      "path": "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py",
      "line": 182,
      "symbol": "\"indexed_attention\" if layer == \"full_attention\" else layer",
      "loc": "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py:182",
      "quote": "\"indexed_attention\" if layer == \"full_attention\" else layer for layer in self.mtp_layer_types",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/configuration_qwen4_moe.py#L182",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "mtp_compat": {
      "kind": "源码明确实现/文档注释",
      "path": "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py",
      "line": 173,
      "symbol": "self.num_mtp_layers = kwargs.get(\"mtp_num_hidden_layers\")",
      "loc": "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py:173",
      "quote": "self.num_mtp_layers = kwargs.get(\"mtp_num_hidden_layers\")",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/configuration_qwen4_moe.py#L173",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "split_ngram_doc": {
      "kind": "源码明确实现/文档注释",
      "path": "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py",
      "line": 64,
      "symbol": "Loading concatenates the shards into a",
      "loc": "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py:64",
      "quote": "Number of checkpoint shards used for each PLE n-gram embedding table. Loading concatenates the shards into a",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/configuration_qwen4_moe.py#L64",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "qwen_decoder": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 1540,
      "symbol": "Qwen4MoeTextDecoderLayer.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:1540",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1540",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "qwen_text_forward": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 1603,
      "symbol": "Qwen4MoeTextModel.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:1603",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1603",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "gdn": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 509,
      "symbol": "Qwen4MoeTextGatedDeltaNet.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:509",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L509",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "gdn_decode": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 564,
      "symbol": "core_attn_out, last_recurrent_state = torch_recurrent_gated_delta_rule(",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:564",
      "quote": "core_attn_out, last_recurrent_state = torch_recurrent_gated_delta_rule(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L564",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "gdn_prefill": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 592,
      "symbol": "chunked_attn_out, chunked_last_recurrent_state = torch_chunk_gated_delta_rule(",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:592",
      "quote": "chunked_attn_out, chunked_last_recurrent_state = torch_chunk_gated_delta_rule(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L592",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "qsa_indexer": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 1315,
      "symbol": "Qwen4MoeTextQSAIndexer.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:1315",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1315",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "qsa_compress": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 1348,
      "symbol": "k = self.k_layernorm(keys.float().mean(dim=2).to(k.dtype))",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:1348",
      "quote": "k = self.k_layernorm(keys.float().mean(dim=2).to(k.dtype))",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1348",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "qsa_select": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 1362,
      "symbol": "return select_compression_indices(scores, attention_mask, self.token_budget",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:1362",
      "quote": "return select_compression_indices(scores, attention_mask, self.token_budget, group_size=group_size, **kwargs)",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1362",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "qsa_mask": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 1465,
      "symbol": "attention_mask = build_attention_mask_from_topk(",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:1465",
      "quote": "attention_mask = build_attention_mask_from_topk(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1465",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "moe_router": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 716,
      "symbol": "Qwen4MoeTextTopKRouter.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:716",
      "quote": "def forward(self, hidden_states):",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L716",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "moe_shared": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 745,
      "symbol": "expert_output = expert_output + shared_expert_output",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:745",
      "quote": "expert_output = expert_output + shared_expert_output",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L745",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "ngram_init": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 797,
      "symbol": "Qwen4MoeTextNGramEmbedding.__init__",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:797",
      "quote": "def __init__(self, config: Qwen4MoeTextConfig, embedding_dim: int, layer_idx: int, ple_layer_index: int = 0):",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L797",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "ngram_forward": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 855,
      "symbol": "Qwen4MoeTextNGramEmbedding.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:855",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L855",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "ngram_device": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 905,
      "symbol": "execution_device = (",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:905",
      "quote": "execution_device = (",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L905",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "ple": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 970,
      "symbol": "Qwen4MoeTextPLELayer.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:970",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L970",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "residual": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 1505,
      "symbol": "Qwen4MoeTextGatedResidual.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:1505",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1505",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "multimodal": {
      "kind": "源码明确实现",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "line": 2633,
      "symbol": "Qwen4MoeForConditionalGeneration.forward",
      "loc": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py:2633",
      "quote": "def forward(",
      "url": "https://github.com/huggingface/transformers/blob/7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L2633",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c"
    },
    "safe_read_metadata": {
      "kind": "源码明确实现",
      "path": "safetensors/src/tensor.rs",
      "line": 390,
      "symbol": "pub fn read_metadata(buffer:",
      "loc": "safetensors/src/tensor.rs:390",
      "quote": "pub fn read_metadata(buffer: &'data [u8]) -> Result<(usize, Metadata), SafeTensorError> {",
      "url": "https://github.com/safetensors/safetensors/blob/a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6/safetensors/src/tensor.rs#L390",
      "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6"
    },
    "safe_header_limit": {
      "kind": "源码明确实现",
      "path": "safetensors/src/tensor.rs",
      "line": 10,
      "symbol": "const MAX_HEADER_SIZE",
      "loc": "safetensors/src/tensor.rs:10",
      "quote": "const MAX_HEADER_SIZE: usize = 100_000_000;",
      "url": "https://github.com/safetensors/safetensors/blob/a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6/safetensors/src/tensor.rs#L10",
      "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6"
    },
    "safe_validate": {
      "kind": "源码明确实现",
      "path": "safetensors/src/tensor.rs",
      "line": 627,
      "symbol": "fn validate(&self)",
      "loc": "safetensors/src/tensor.rs:627",
      "quote": "fn validate(&self) -> Result<usize, SafeTensorError> {",
      "url": "https://github.com/safetensors/safetensors/blob/a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6/safetensors/src/tensor.rs#L627",
      "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6"
    },
    "safe_offsets": {
      "kind": "源码明确实现",
      "path": "safetensors/src/tensor.rs",
      "line": 637,
      "symbol": "return Err(SafeTensorError::InvalidOffset",
      "loc": "safetensors/src/tensor.rs:637",
      "quote": "return Err(SafeTensorError::InvalidOffset(tensor_name.to_string()));",
      "url": "https://github.com/safetensors/safetensors/blob/a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6/safetensors/src/tensor.rs#L637",
      "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6"
    },
    "safe_deserialize": {
      "kind": "源码明确实现",
      "path": "safetensors/src/tensor.rs",
      "line": 446,
      "symbol": "pub fn deserialize(buffer:",
      "loc": "safetensors/src/tensor.rs:446",
      "quote": "pub fn deserialize(buffer: &'data [u8]) -> Result<Self, SafeTensorError> {",
      "url": "https://github.com/safetensors/safetensors/blob/a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6/safetensors/src/tensor.rs#L446",
      "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6"
    },
    "model_card_overview": {
      "kind": "模型文件明确内容",
      "path": "README.md",
      "line": 43,
      "symbol": "Number of Parameters: 35B with 3B activated",
      "loc": "README.md:43",
      "quote": "- Number of Parameters: 35B with 3B activated, plus 20B n-gram embedding and 2B MTP",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/README.md",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "model_card_layout": {
      "kind": "模型文件明确内容",
      "path": "README.md",
      "line": 48,
      "symbol": "Hidden Layout: 10 ×",
      "loc": "README.md:48",
      "quote": "- Hidden Layout: 10 × (3 × (Gated DeltaNet → MoE) → 1 × (Qwen Sparse Attention → MoE))",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/README.md",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "model_card_experts": {
      "kind": "模型文件明确内容",
      "path": "README.md",
      "line": 61,
      "symbol": "Number of Activated Experts: 8 Routed + 1 Shared",
      "loc": "README.md:61",
      "quote": "- Number of Activated Experts: 8 Routed + 1 Shared",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/README.md",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "model_card_tokenizer": {
      "kind": "模型文件明确内容",
      "path": "README.md",
      "line": 107,
      "symbol": "resulting token IDs can be different",
      "loc": "README.md:107",
      "quote": "For ecosystems that rely on Jinja chat templates, we include one in [`tokenizer-compat/`](./tokenizer-compat/) for backward compatibility only. Please note that although it produces the same formatted text, the resulting token IDs can be different, since the reference implementation distinguishes control tokens from regular tokens at the ID level.",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/README.md",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "model_card_trust": {
      "kind": "模型文件明确内容",
      "path": "README.md",
      "line": 105,
      "symbol": "trust_remote_code=True",
      "loc": "README.md:105",
      "quote": "Along with the model weights, we release a reference implementation of the Qwen4 Tokenizer/Processor. It ships with the original BPE vocabulary and provides methods for formatting messages into token sequences and parsing messages from generated token sequences. The implementation additionally depends on `tiktoken`, and `trust_remote_code=True` is required when creating the tokenizer instance. We recommend using this implementation.",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/README.md",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "model_card_sampling": {
      "kind": "模型文件明确内容",
      "path": "README.md",
      "line": 116,
      "symbol": "Thinking Mode: `temperature=1.0`",
      "loc": "README.md:116",
      "quote": "> - Thinking Mode: `temperature=1.0`, `top_p=0.95`, `top_k=20`, `min_p=0.0`, `presence_penalty=0.0`, `repetition_penalty=1.0`",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/README.md",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "model_configuration": {
      "kind": "模型文件明确内容",
      "path": "configuration.json",
      "line": 1,
      "symbol": "\"task\"",
      "loc": "configuration.json:1",
      "quote": "{\"task\":\"image-text-to-text\"}",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/configuration.json",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "custom_tokenizer": {
      "kind": "模型文件明确内容",
      "path": "tokenization_qwen4.py",
      "line": 23,
      "symbol": "class Qwen4Tokenizer",
      "loc": "tokenization_qwen4.py:23",
      "quote": "class Qwen4Tokenizer(PreTrainedTokenizer):",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/tokenization_qwen4.py",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "custom_encoding": {
      "kind": "模型文件明确内容",
      "path": "encoding_qwen4.py",
      "line": 120,
      "symbol": "class Qwen4ChatEncoder",
      "loc": "encoding_qwen4.py:120",
      "quote": "class Qwen4ChatEncoder:",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/encoding_qwen4.py",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    },
    "custom_detector": {
      "kind": "模型文件明确内容",
      "path": "qwen4_detector.py",
      "line": 140,
      "symbol": "class",
      "loc": "qwen4_detector.py:140",
      "quote": "class Qwen4Detector(BaseFormatDetector):",
      "url": "https://www.modelscope.cn/models/Qwen/Qwen4-35B-A3B/resolve/be841953a262e728c8cee0ce171d052a070ad512/qwen4_detector.py",
      "commit": "be841953a262e728c8cee0ce171d052a070ad512"
    }
  },
  "source_manifest": [
    {
      "key": "ms_snapshot",
      "repo": "modelscope/modelscope",
      "commit": "53525f503f795e6d7d941b42c075b48824b497d9",
      "path": "modelscope/hub/snapshot_download.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/modelscope/modelscope@53525f503f795e6d7d941b42c075b48824b497d9/modelscope/hub/snapshot_download.py"
    },
    {
      "key": "hub_snapshot",
      "repo": "modelscope/modelscope_hub",
      "commit": "e14ebbd785c2862198a05120821b948ff1d086de",
      "path": "src/modelscope_hub/compat/snapshot_download.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/modelscope/modelscope_hub@e14ebbd785c2862198a05120821b948ff1d086de/src/modelscope_hub/compat/snapshot_download.py"
    },
    {
      "key": "auto_config",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/models/auto/configuration_auto.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/configuration_auto.py"
    },
    {
      "key": "auto_tokenizer",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/models/auto/tokenization_auto.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/tokenization_auto.py"
    },
    {
      "key": "auto_processor",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/models/auto/processing_auto.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/processing_auto.py"
    },
    {
      "key": "auto_mappings",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/models/auto/auto_mappings.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/auto_mappings.py"
    },
    {
      "key": "modeling_auto",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/models/auto/modeling_auto.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/auto/modeling_auto.py"
    },
    {
      "key": "modeling_utils",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/modeling_utils.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/modeling_utils.py"
    },
    {
      "key": "dynamic_module",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/dynamic_module_utils.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/dynamic_module_utils.py"
    },
    {
      "key": "generation_config",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/generation/configuration_utils.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/configuration_utils.py"
    },
    {
      "key": "generation_utils",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/generation/utils.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/generation/utils.py"
    },
    {
      "key": "qwen_config",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/configuration_qwen4_moe.py"
    },
    {
      "key": "qwen_model",
      "repo": "huggingface/transformers",
      "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
      "path": "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/huggingface/transformers@7c10499824af65dad91c0f7e0122ab6282d5994c/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py"
    },
    {
      "key": "safe_tensor",
      "repo": "safetensors/safetensors",
      "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6",
      "path": "safetensors/src/tensor.rs",
      "retrieved_from": "https://cdn.jsdelivr.net/gh/safetensors/safetensors@a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6/safetensors/src/tensor.rs"
    }
  ],
  "unconfirmed": [
    "未在源码中确认：仅凭目录无法推出 vLLM/SGLang 的进程、线程、QoS 或生产限流模型。",
    "未在源码中确认：未读取 33 个 Safetensors 的实体 Header，因此不报告逐张量 shape/dtype；页面中的张量名和物理位置来自 index.json。",
    "推断：physical_weight_bytes - index.metadata.total_size 包含各分片 Header 等物理封装差异，不能全部等同为某一种固定开销。",
    "未在源码中确认：configuration.json 在此样本只有 task 字段；本教程不声称 Transformers AutoConfig 会读取它。"
  ]
};
