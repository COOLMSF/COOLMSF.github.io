#!/usr/bin/env python3
"""chibicc 静态扫描器：所有结构性事实由脚本从源码解析生成，禁止手抄。
输出 data/facts.json：
- meta:       基线 commit/日期/文件规模/各种计数
- symbols:    关键函数与结构体 "path:line"
- structs:    核心结构体字段表（Token/Type/Member/Node/Obj/Initializer/Scope/Macro/HashMap ...）
- tokenKinds / nodeKinds / typeKinds: 三个枚举全量
- keywords:   tokenize.c is_keyword() 关键字表
- puncts:     tokenize.c read_punct() 标点表
- cliOptions: main.c parse_args() 里解析的全部选项（含被忽略的）
- takeArg:    take_arg() 里需要带参数的选项
- defaults:   main.c 文件作用域开关的默认值
- constants:  #define 数值常量（GP_MAX/FP_MAX/INIT_SIZE/...）
- exprChain:  parse.c 表达式优先级阶梯（函数 + 语法注释 + 行号）
- testFiles:  test/ 目录测试用例与行数
"""
import json
import os
import re
import subprocess

REPO = os.path.expanduser("~/git/chibicc")
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "facts.json")
_cache = {}


def lines(path):
    if path not in _cache:
        with open(os.path.join(REPO, path), encoding="utf-8") as f:
            _cache[path] = f.read().splitlines()
    return _cache[path]


def find_line(path, pattern, start=1):
    rx = re.compile(pattern)
    ls = lines(path)
    for i in range(start - 1, len(ls)):
        if rx.search(ls[i]):
            return i + 1
    return None


def loc(path, pattern, start=1):
    n = find_line(path, pattern, start)
    if n is None:
        raise ValueError(f"symbol not found: {path} :: {pattern}")
    return f"{path}:{n}"


def find_func_def(path, name):
    """函数定义行：定义在行首（无反斜杠缩进），名字后跟 '('，参数表配平后紧跟 '{'。
    原型（以 ';' 结尾）与调用（有缩进）都会被排除。"""
    ls = lines(path)
    rx = re.compile(r"\b" + re.escape(name) + r"\s*\(")
    for i, l in enumerate(ls):
        if not l or l[0].isspace():
            continue
        m = rx.search(l)
        if not m:
            continue
        # 名字之前必须是类型声明的一部分（不含 '=' '/' 'return'）
        prefix = l[:m.start()]
        if any(c in prefix for c in "=;{}") or prefix.strip().endswith("return"):
            continue
        # 从 '(' 开始配平，允许跨行（最多 4 行）
        depth = 0
        j = i
        seg = l[m.end() - 1:]
        done = False
        while True:
            for ch in seg:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
            if depth == 0:
                k = seg.rfind(")")
                tail = seg[k + 1:].strip()
                if tail.startswith("{") or tail == "":
                    # 参数表配平；看同行或下一行是否 '{'
                    if tail.startswith("{"):
                        done = True
                    elif j + 1 < len(ls) and ls[j + 1].strip().startswith("{"):
                        done = True
                break
            j += 1
            if j >= len(ls) or j - i > 4:
                break
            seg = ls[j]
        if done:
            return i + 1
    return None


# --------------------------------------------------------------- 符号表
# (key, path, name, kind)
SYMBOLS = []


def S(key, path, name, kind="func"):
    SYMBOLS.append((key, path, name, kind))


# main.c
for n in ["main", "parse_args", "take_arg", "add_default_include_paths", "define",
          "parse_opt_x", "quote_makefile", "open_file", "endswith", "replace_extn",
          "cleanup", "create_tmpfile", "run_subprocess", "run_cc1", "print_tokens",
          "in_std_include_path", "print_dependencies", "must_tokenize_file",
          "append_tokens", "cc1", "assemble", "find_file", "file_exists",
          "find_libpath", "find_gcc_libpath", "run_linker", "get_file_type", "usage"]:
    S(n, "main.c", n)
# tokenize.c
for n in ["error", "verror_at", "error_at", "error_tok", "warn_tok", "equal", "skip",
          "consume", "new_token", "startswith", "read_ident", "from_hex", "read_punct",
          "is_keyword", "read_escaped_char", "string_literal_end", "read_string_literal",
          "read_utf16_string_literal", "read_utf32_string_literal", "read_char_literal",
          "convert_pp_int", "convert_pp_number", "convert_pp_tokens", "add_line_numbers",
          "tokenize_string_literal", "tokenize", "read_file", "get_input_files", "new_file",
          "canonicalize_newline", "remove_backslash_newline", "read_universal_char",
          "convert_universal_chars", "tokenize_file"]:
    S(n, "tokenize.c", n)
# preprocess.c
for n in ["is_hash", "skip_line", "copy_token", "new_eof", "new_hideset", "hideset_union",
          "hideset_contains", "hideset_intersection", "add_hideset", "append",
          "skip_cond_incl2", "skip_cond_incl", "quote_string", "new_str_token",
          "copy_line", "new_num_token", "read_const_expr", "eval_const_expr",
          "push_cond_incl", "find_macro", "add_macro", "read_macro_params",
          "read_macro_definition", "read_macro_arg_one", "read_macro_args", "find_arg",
          "join_tokens", "stringize", "paste", "has_varargs", "subst", "expand_macro",
          "search_include_paths", "search_include_next", "read_include_filename",
          "detect_include_guard", "include_file", "read_line_marker", "preprocess2",
          "define_macro", "undef_macro", "add_builtin", "file_macro", "line_macro",
          "counter_macro", "timestamp_macro", "base_file_macro", "format_date",
          "format_time", "init_macros", "getStringKind", "join_adjacent_string_literals",
          "preprocess"]:
    S(n, "preprocess.c", n)
# parse.c
for n in ["align_down", "enter_scope", "leave_scope", "find_var", "find_tag", "new_node",
          "new_binary", "new_unary", "new_num", "new_long", "new_ulong", "new_var_node",
          "new_vla_ptr", "new_cast", "push_scope", "new_initializer", "new_var", "new_lvar",
          "new_gvar", "new_unique_name", "new_anon_gvar", "new_string_literal", "get_ident",
          "find_typedef", "push_tag_scope", "declspec", "func_params", "array_dimensions",
          "type_suffix", "pointers", "declarator", "abstract_declarator", "typename",
          "is_end", "consume_end", "enum_specifier", "typeof_specifier", "compute_vla_size",
          "new_alloca", "declaration", "skip_excess_element", "string_initializer",
          "array_designator", "struct_designator", "designation", "count_array_init_elements",
          "array_initializer1", "array_initializer2", "struct_initializer1",
          "struct_initializer2", "union_initializer", "initializer2", "copy_struct_type",
          "initializer", "init_desg_expr", "create_lvar_init", "lvar_initializer",
          "read_buf", "write_buf", "write_gvar_data", "gvar_initializer", "is_typename",
          "asm_stmt", "stmt", "compound_stmt", "expr_stmt", "expr", "eval", "eval2",
          "eval_rval", "is_const_expr", "const_expr", "eval_double", "to_assign", "assign",
          "conditional", "logor", "logand", "bitor", "bitxor", "bitand", "equality",
          "relational", "shift", "new_add", "new_sub", "add", "mul", "cast", "unary",
          "struct_members", "attribute_list", "struct_union_decl", "struct_decl",
          "union_decl", "get_struct_member", "struct_ref", "new_inc_dec", "postfix",
          "funcall", "generic_selection", "primary", "parse_typedef", "create_param_lvars",
          "resolve_goto_labels", "find_func", "mark_live", "function", "global_variable",
          "is_function", "scan_globals", "declare_builtin_functions", "parse"]:
    S(n, "parse.c", n)
# type.c
for n in ["new_type", "is_integer", "is_flonum", "is_numeric", "is_compatible", "copy_type",
          "pointer_to", "func_type", "array_of", "vla_of", "enum_type", "struct_type",
          "get_common_type", "usual_arith_conv", "add_type"]:
    S(n, "type.c", n)
# codegen.c
for n in ["println", "count", "push", "pop", "pushf", "popf", "align_to", "reg_dx", "reg_ax",
          "gen_addr", "load", "store", "cmp_zero", "getTypeId", "cast", "has_flonum",
          "has_flonum1", "has_flonum2", "push_struct", "push_args2", "push_args",
          "copy_ret_buffer", "copy_struct_reg", "copy_struct_mem", "builtin_alloca",
          "gen_expr", "gen_stmt", "assign_lvar_offsets", "emit_data", "store_fp", "store_gp",
          "emit_text", "codegen"]:
    S(n, "codegen.c", n)
# hashmap.c / strings.c / unicode.c
for n in ["fnv_hash", "rehash", "match", "get_entry", "get_or_insert_entry", "hashmap_get",
          "hashmap_get2", "hashmap_put", "hashmap_put2", "hashmap_delete", "hashmap_delete2",
          "hashmap_test"]:
    S(n, "hashmap.c", n)
for n in ["strarray_push", "format"]:
    S(n, "strings.c", n)
for n in ["encode_utf8", "decode_utf8", "is_ident1", "is_ident2", "display_width"]:
    S(n, "unicode.c", n)

# 结构体：named struct 与 anon typedef struct 两种
STRUCTS = [
    ("struct_StringArray", "chibicc.h", "StringArray", True),
    ("struct_Token", "chibicc.h", "Token", False),
    ("struct_File", "chibicc.h", "File", True),
    ("struct_Obj", "chibicc.h", "Obj", False),
    ("struct_Relocation", "chibicc.h", "Relocation", False),
    ("struct_Node", "chibicc.h", "Node", False),
    ("struct_Type", "chibicc.h", "Type", False),
    ("struct_Member", "chibicc.h", "Member", False),
    ("struct_HashEntry", "chibicc.h", "HashEntry", True),
    ("struct_HashMap", "chibicc.h", "HashMap", True),
    ("struct_Scope", "parse.c", "Scope", False),
    ("struct_VarScope", "parse.c", "VarScope", True),
    ("struct_VarAttr", "parse.c", "VarAttr", True),
    ("struct_Initializer", "parse.c", "Initializer", False),
    ("struct_InitDesg", "parse.c", "InitDesg", False),
    ("struct_MacroParam", "preprocess.c", "MacroParam", False),
    ("struct_MacroArg", "preprocess.c", "MacroArg", False),
    ("struct_Macro", "preprocess.c", "Macro", False),
    ("struct_CondIncl", "preprocess.c", "CondIncl", False),
    ("struct_Hideset", "preprocess.c", "Hideset", False),
]
STRUCT_DESC = {
    "StringArray": "可增长字符串数组：driver 用它收集 include 路径、输入文件、临时文件与链接参数。",
    "Token": "词法单元：kind + 源文本切片（loc/len）+ 链指针 next；数值 token 额外带 val/fval/ty；宏展开过的 token 带 origin 与 hideset。",
    "File": "一个输入文件：文件名、编号、全文内容、#line 覆写的 display_name 与行号偏移。",
    "Obj": "变量或函数（全局/局部统一表示）：类型、对齐、栈偏移 offset；函数带 params/body/locals/stack_size，全局带 init_data/rel。",
    "Relocation": "全局变量初始化里指向另一个符号的那 8 个字节：写在 init_data 的哪个 offset、哪个符号名(+addend)。",
    "Node": "AST 节点：kind + ty + tok + 通用指针槽位（lhs/rhs/cond/then/els/body/args/member/var...），一种联合体式的「万能节点」。",
    "Type": "类型：kind/size/align/is_unsigned；指针与数组共用 base；函数类型带 return_ty/params/is_variadic；结构体带 members。",
    "Member": "结构体/联合体的一个成员：偏移 offset、位域 bit_offset/bit_width、下标 idx。",
    "HashEntry": "哈希表桶：key 指针 + keylen + val（删除时 key 置 TOMBSTONE）。",
    "HashMap": "开放寻址线性探测哈希表：桶数组 + 容量 + 已用计数（used 区分与 tombstone）。",
    "Scope": "块作用域：两个 HashMap（vars 装变量/typedef/枚举常量，tags 装 struct/union/enum 标签）。",
    "VarScope": "作用域里一个名字绑定的三种可能：变量对象 / typedef 类型 / 枚举类型+枚举值。",
    "VarAttr": "声明属性（存储类）：typedef/static/extern/inline/tls 与 _Alignas 对齐。",
    "Initializer": "初始化器树：聚合类型（数组/结构体/联合）有 children[]，标量有 expr；is_flexible 表示长度待定的柔性数组。",
    "InitDesg": "局部变量初始化器的「设计位置」链：第几个下标 idx → 哪个成员 member → 哪个变量 var。",
    "MacroParam": "宏形参名链表。",
    "MacroArg": "宏实参：名字 + 展开前的 token 列表（is_va_args 标记 ... 收集的可变参数）。",
    "Macro": "一个宏定义：名字、对象式/函数式、形参表、宏体 token 链表；handler 非空表示 __LINE__ 这类内建动态宏。",
    "CondIncl": "#if/#elif/#else 嵌套栈的一帧：当前在哪个分支、对应 token、这一层是否被包含。",
    "Hideset": "宏展开的「已用过集合」：挂在 token 上的名字链表，防止递归宏无限展开。",
}

CAT = {
    "输出与阶段": "-o/-S/-c/-E 这类决定产物形态的开关",
    "预处理": "#include/#define/-D/-U/-I 等预处理行为",
    "依赖生成": "-M/-MD/-MMD/-MF/-MT/-MQ/-MP：给 make 生成依赖规则",
    "链接": "-l/-L/-Wl,/-Xlinker/-static/-shared/-s：透传给 ld 或影响 crt 选择",
    "诊断与内部": "-###/-cc1/-cc1-input/-cc1-output/-hashmap-test：两段式内部通道与自测",
    "兼容/被忽略": "认识但直接 continue 的选项：-O/-W/-g/-std= 等，不产生任何代码",
}
NOTE = {
    "-###": ("诊断与内部", "把将执行的子命令命令行打到 stderr；打印后仍照常 fork/exec，并非 dry-run（run_subprocess 开头判 opt_hash_hash_hash）"),
    "-cc1": ("诊断与内部", "内部标志：本进程只做 预处理→解析→代码生成，产出汇编文本"),
    "--help": ("输出与阶段", "打印 usage 到 stderr 后 exit(0)；usage 只印一行 \"chibicc [ -o <path> ] <file>\""),
    "-o": ("输出与阶段", "输出文件名；-o path 与 -opath 两种写法（!strncmp(argv[i], \"-o\", 2)）"),
    "-S": ("输出与阶段", "只编译到汇编 .s（run_cc1 直接写 output，不调 as）"),
    "-fcommon": ("输出与阶段", "默认就是 true：暂定定义输出为 .comm 公共符号（GCC 10 前的旧默认）"),
    "-fno-common": ("输出与阶段", "关掉 -fcommon：暂定定义进 .bss，不再合并重复定义"),
    "-c": ("输出与阶段", "编译 + 汇编出 .o，不链接（.c → tmp.s → 你的.o）"),
    "-E": ("输出与阶段", "只跑预处理，把 token 还原成文本打印并 return（parse 之前就返回）；隐含 -x c"),
    "-I": ("预处理", "追加头文件搜索目录（-I dir 与 -Idir 都认；-I 在 -idirafter 之前生效）"),
    "-D": ("预处理", "-D name 定义成 1；-D name=val 带替换体（取第一个 '=' 切分）"),
    "-U": ("预处理", "undef_macro：从宏表里删掉"),
    "-include": ("预处理", "先把指定文件 tokenize 并插到主文件 token 前面（opt_include 列表）"),
    "-x": ("预处理", "指定输入语言：c / assembler / none（parse_opt_x）"),
    "-l": ("链接", "不以 .o 结尾的 -lfoo 直接进 input_paths，之后转 ld_args 透传"),
    "-Wl,": ("链接", "逗号切分后逐个透传给 ld"),
    "-Xlinker": ("链接", "把下一个参数原样追加到 ld_extra_args"),
    "-s": ("链接", "透传 -s 给 ld（去符号表；注意！：这是链接选项不是 -S 汇编）"),
    "-M": ("依赖生成", "只打印 make 依赖规则（print_dependencies 后 return，不编译）"),
    "-MF": ("依赖生成", "依赖列表写进指定文件（否则按 -MD/-o 推导 .d）"),
    "-MP": ("依赖生成", "给每个依赖头文件补一条空规则，防 make 因删掉的头文件报错"),
    "-MT": ("依赖生成", "指定依赖规则的目标名；多次 -MT 用空格拼接"),
    "-MD": ("依赖生成", "编译的同时写 .d 依赖文件"),
    "-MQ": ("依赖生成", "同 -MT，但对 make 元字符（$、#、空格）做转义"),
    "-MMD": ("依赖生成", "同 -MD，但 -MMD 额外把系统头目录（std_include_paths）下的依赖过滤掉"),
    "-fpic": ("输出与阶段", "开 PIC：全局/函数地址用 @GOTPCREL(%rip)，TLS 用 data16 lea @tlsgd + __tls_get_addr@PLT"),
    "-fPIC": ("输出与阶段", "与 -fpic 同一个判等分支（!strcmp(a,\"-fpic\") || !strcmp(a,\"-fPIC\")）"),
    "-cc1-input": ("诊断与内部", "cc1 阶段输入文件名 → base_file"),
    "-cc1-output": ("诊断与内部", "cc1 阶段汇编输出文件名 → output_file"),
    "-idirafter": ("预处理", "本意是追加到搜索顺序最后的头文件目录（解析完所有 -I 之后才入 include_paths）；但本 commit 的 main.c:285 写成 argv[i++] 把字面量压入、目录参数被跳过（疑似实现疏漏）"),
    "-static": ("链接", "透传 -static 给 ld，并在链接行加 --start-group -lgcc -lgcc_eh -lc --end-group"),
    "-shared": ("链接", "透传 -shared；crt 文件换成 crti.o + crtbeginS.o / crtendS.o"),
    "-L": ("链接", "-L dir 与 -Ldir 都认，压成 -L 和 dir 两个参数进 ld_extra_args"),
    "-hashmap-test": ("诊断与内部", "跑内置 HashMap 自测（5000 次 insert/delete）后 exit(0)"),
}
IGNORED = {
    "-O": "-O/-O0/-O2... 一律被吞掉：chibicc 没有任何优化器",
    "-W": "-W 系警告开关被吞掉；它自己的警告（warn_tok）目前只在 uncommon 场景用",
    "-g": "-g 调试信息开关被吞掉；但代码生成里始终发射 .loc（汇编级别行号）",
    "-std=": "-std=c11 等被吞掉：只支持 C11 子集 + GNU 扩展，无法切换方言",
    "-ffreestanding": "被吞掉；chibicc 的 include/ 本身就是 freestanding 头",
    "-fno-builtin": "被吞掉，无内建函数优化",
    "-fno-omit-frame-pointer": "被吞掉：chibicc 永远保留 %rbp 帧指针（prologue 固定 push %rbp; mov %rsp,%rbp）",
    "-fno-stack-protector": "被吞掉：本来就不插栈保护",
    "-fno-strict-aliasing": "被吞掉：没有类型别名优化",
    "-m64": "被吞掉：只生成 x86-64 代码",
    "-mno-red-zone": "被吞掉：chibicc 不利用 red zone，调用栈永远按 16 字节对齐",
    "-w": "被吞掉：没有警告等级概念",
}


def scan_meta():
    commit = subprocess.check_output(["git", "-C", REPO, "log", "-1", "--format=%h"], text=True).strip()
    date = subprocess.check_output(["git", "-C", REPO, "log", "-1", "--format=%ad", "--date=short"], text=True).strip()
    c_files = sorted(f for f in os.listdir(REPO) if f.endswith(".c"))
    h_files = sorted(f for f in os.listdir(REPO) if f.endswith(".h"))
    mod = {}
    c_lines = h_lines = 0
    for f in c_files:
        n = len(lines(f))
        mod[f] = n
        c_lines += n
    for f in h_files:
        n = len(lines(f))
        mod[f] = n
        h_lines += n
    test_files = sorted(f for f in os.listdir(os.path.join(REPO, "test")) if f.endswith(".c"))
    return dict(
        repo="~/git/chibicc", commit=commit, date=date,
        cFiles=len(c_files), hFiles=len(h_files), cLines=c_lines, hLines=h_lines,
        totalLines=c_lines + h_lines, moduleLines=mod,
        testFiles=len(test_files),
    )


def scan_symbols():
    out = {}
    for key, path, name, kind in SYMBOLS:
        n = find_func_def(path, name)
        if n is None:
            raise ValueError(f"func def not found: {path} :: {name}")
        out[key] = f"{path}:{n}"
    for key, path, name, anon in STRUCTS:
        ls = lines(path)
        n = None
        if anon:
            # 匿名 typedef：先找 "} Name;" 收尾行，再往回找同块的 "typedef struct {"
            for j, l in enumerate(ls):
                if re.match(r"^\}\s*" + re.escape(name) + r";", l):
                    for k in range(j, max(-1, j - 40), -1):
                        if re.match(r"^typedef struct \{", ls[k]):
                            n = k + 1
                            break
                    if n:
                        break
        else:
            pat = re.compile(r"^struct " + re.escape(name) + r" \{")
            for i, l in enumerate(ls):
                if pat.search(l):
                    n = i + 1
                    break
        if not n:
            raise ValueError(f"struct not found: {path} :: {name}")
        out[key] = f"{path}:{n}"
    return out


def _strip_comment(line, in_block):
    out = ""
    i = 0
    while i < len(line):
        if in_block:
            j = line.find("*/", i)
            if j < 0:
                return out, True
            i = j + 2
            in_block = False
            continue
        j = line.find("/*", i)
        k = line.find("//", i)
        if j >= 0 and (k < 0 or j < k):
            out += line[i:j]
            i = j + 2
            in_block = True
            continue
        if k >= 0:
            out += line[i:k]
            return out, False
        out += line[i:]
        break
    return out, in_block


def scan_structs(symbols):
    out = []
    for key, path, name, anon in STRUCTS:
        start = int(symbols[key].split(":")[1])
        ls = lines(path)
        fields = []
        in_block = False
        depth = 0
        opened = False
        for i in range(start - 1, len(ls)):
            raw = ls[i]
            code, in_block = _strip_comment(raw, in_block)
            for ch in code:
                if ch == "{":
                    depth += 1
                    opened = True
                elif ch == "}":
                    depth -= 1
            if i == start - 1:
                # 第一行的 '{' 已计数；同一行若直接结束（不会发生）也继续
                continue
            code = code.strip()
            if code.startswith("}"):
                break
            if code.endswith(";") and "(" not in code:
                m = re.match(r"^(.*?)([A-Za-z_]\w*)(\[[^\]]*\])?;$", code)
                if not m:
                    raise ValueError(f"field parse failed {path}:{i+1}: {code!r}")
                ty = m.group(1).strip()
                arr = m.group(3) or ""
                fname = m.group(2)
                if arr:
                    ty = ty + " " + arr
                # 原行里的注释
                cm = re.search(r"//\s*(.*)$", raw)
                note = cm.group(1).strip() if cm else ""
                fields.append(dict(name=fname, type=ty, note=note, line=i + 1))
        # 找到 '}' 那行号
        out.append(dict(name=name, path=path, line=start, desc=STRUCT_DESC.get(name, ""), fields=fields))
    return out


def scan_enums(path, name_pat):
    """扫描文件内所有匿名 enum 块，收集匹配 name_pat 的枚举项（跨 TokenKind/NodeKind/TypeKind）。"""
    ls = lines(path)
    out = []
    inside = False
    for i, l in enumerate(ls):
        if re.match(r"^typedef enum \{", l):
            inside = True
            continue
        if inside and re.match(r"^\}", l):
            inside = False
            continue
        if not inside:
            continue
        m = re.match(r"^\s*(" + name_pat + r")\s*,?\s*(?://\s*(.*))?$", l)
        if m:
            out.append(dict(name=m.group(1), note=(m.group(2) or "").strip(), line=i + 1))
    return out


def scan_string_array(path, from_line, to_line):
    """解析 from_line..to_line 区间里的 C 字符串字面量（用于关键字表/标点表）。"""
    out = []
    ls = lines(path)
    for i in range(from_line - 1, to_line):
        for m in re.finditer(r'"((?:[^"\\]|\\.)+)"', ls[i]):
            out.append(dict(name=m.group(1), line=i + 1))
    return out


def scan_keywords():
    ls = lines("tokenize.c")
    start = find_line("tokenize.c", r"static char \*kw\[\] = \{", 160)
    end = find_line("tokenize.c", r"^\s*\};", start)
    return scan_string_array("tokenize.c", start, end)


def scan_puncts():
    ls = lines("tokenize.c")
    start = find_line("tokenize.c", r"static char \*kw\[\] = \{", 143)
    end = find_line("tokenize.c", r"^\s*\};", start)
    return scan_string_array("tokenize.c", start, end)


def scan_take_arg():
    start = find_line("main.c", r"static bool take_arg\(char \*arg\) \{")
    out = []
    for i in range(start - 1, start + 12):
        for m in re.finditer(r'"(-[^"]+)"', lines("main.c")[i]):
            out.append(dict(flag=m.group(1), line=i + 1))
    return out


def scan_cli():
    out = []
    ls = lines("main.c")
    start = find_line("main.c", r"static void parse_args\(int argc, char \*\*argv\) \{")
    end = find_line("main.c", r"^static FILE \*open_file", start)
    take = {t["flag"] for t in scan_take_arg()}
    for i in range(start - 1, end):
        l = ls[i]
        # 精确匹配 !strcmp(argv[i], "...")
        for m in re.finditer(r'!strcmp\(argv\[i\], "([^"]+)"\)', l):
            flag = m.group(1)
            out.append(dict(flag=flag, line=i + 1, match="exact", prefix=0,
                            takesArg=flag in take, ignored=False))
        # 前缀匹配 !strncmp(argv[i], "...", N)
        for m in re.finditer(r'!strncmp\(argv\[i\], "([^"]+)", (\d+)\)', l):
            flag = m.group(1)
            out.append(dict(flag=flag, line=i + 1, match="prefix", prefix=int(m.group(2)),
                            takesArg=flag in take, ignored=False))
    # ignored 块（注释 "These options are ignored for now."）
    ig_start = find_line("main.c", r"These options are ignored for now")
    ig_end = find_line("main.c", r"^      continue;", ig_start)
    ignored = []
    for i in range(ig_start, ig_end):
        l = ls[i]
        for m in re.finditer(r'"(?:-|)([^"]*)"', l):
            pass
        for m in re.finditer(r'strncmp\(argv\[i\], "([^"]+)", \d+\)', l):
            ignored.append(dict(prefix_flag=m.group(1), line=i + 1))
        for m in re.finditer(r'!strcmp\(argv\[i\], "([^"]+)"\)', l):
            ignored.append(dict(prefix_flag=m.group(1), line=i + 1))
    # 合并：每个 CLI 选项挂上分类与说明
    res = []
    for o in out:
        f = o["flag"]
        if f in NOTE:
            cat, note = NOTE[f]
        elif f in IGNORED:
            cat, note = "兼容/被忽略", IGNORED[f]
        else:
            raise ValueError(f"CLI option has no NOTE: {f}")
        o["cat"] = cat
        o["note"] = note
        res.append(o)
    # 被忽略选项：把前缀归类成一项一项
    for it in ignored:
        pf = it["prefix_flag"]
        key = pf if pf in IGNORED else None
        if key is None:
            # -std= 这类
            for k in IGNORED:
                if pf == k:
                    key = k
        if key is None:
            raise ValueError(f"ignored flag has no NOTE: {pf}")
        if any(r["flag"] == pf for r in res):
            for r in res:
                if r["flag"] == pf:
                    r["ignored"] = True
                    break
            continue
        res.append(dict(flag=pf, line=it["line"], match="prefix" if pf.endswith("=") or pf in ("-O", "-W", "-g") else "exact",
                        prefix=0, takesArg=False, ignored=True, cat="兼容/被忽略", note=IGNORED[key]))
    return res, ignored


def scan_defaults():
    ls = lines("main.c")
    out = []
    for i in range(6, 36):
        l = ls[i]
        m = re.match(r"^(?:static\s+)?(bool|char\s*\*|StringArray|FileType|int)\s+(\w+)(?:\s*=\s*([^;]+))?;$", l)
        if not m:
            continue
        ty, name, val = m.group(1), m.group(2), m.group(3)
        if val is not None:
            v = val.strip()
        elif ty == "bool":
            v = "false"
        elif ty == "char *":
            v = "NULL"
        elif ty == "StringArray":
            v = "{}（空数组）"
        elif ty == "FileType":
            v = "FILE_NONE(0)"
        else:
            v = "0"
        if not name.startswith("opt_"):
            continue
        out.append(dict(name=name, type=ty.replace(" ", ""), value=v, line=i + 1))
    return out


def scan_constants():
    out = []
    for path in ("codegen.c", "hashmap.c"):
        for i, l in enumerate(lines(path)):
            m = re.match(r"^#define\s+(\w+)\s+(\d+)\s*$", l)
            if m:
                name, val = m.group(1), int(m.group(2))
                if name in ("GP_MAX", "FP_MAX"):
                    note = "整数参数寄存器上限（rdi/rsi/rdx/rcx/r8/r9）" if name == "GP_MAX" else "浮点参数寄存器上限（xmm0-xmm7）"
                elif name == "INIT_SIZE":
                    note = "HashMap 初始桶数（2^4）"
                elif name == "HIGH_WATERMARK":
                    note = "used*100/capacity >= 70 触发 rehash"
                else:
                    note = "rehash 后保持 used*100/capacity < 50（装填率 < 50%）"
                out.append(dict(name=name, value=str(val), path=path, line=i + 1, note=note))
    return out


def scan_expr_chain():
    ls = lines("parse.c")
    chain = ["expr", "assign", "conditional", "logor", "logand", "bitor", "bitxor",
             "bitand", "equality", "relational", "shift", "add", "mul", "cast",
             "unary", "postfix", "primary"]
    out = []
    for fn in chain:
        n = find_func_def("parse.c", fn)
        # 往上找语法注释 "// fn = ..."（可跨行）
        g = None
        j = n - 2
        while j >= 0 and j >= n - 12:
            l = ls[j]
            if re.match(r"^//\s*" + re.escape(fn) + r"\s*=", l):
                parts = []
                k = j
                while k < n and ls[k].startswith("//"):
                    parts.append(re.sub(r"^//\s?", "", ls[k]))
                    k += 1
                g = " ".join(parts)
                break
            if l and not l.startswith("//"):
                break
            j -= 1
        out.append(dict(fn=fn, grammar=g or "（无语法注释：见函数体）", line=n))
    return out


def scan_builtin_types():
    """type.c 顶部 14 个预定义类型单例：kind/size/align/is_unsigned。"""
    out = []
    for i, l in enumerate(lines("type.c")[:25]):
        m = re.match(r"^Type \*(ty_\w+) = &\(Type\)\{(TY_\w+), (\d+), (\d+)(?:, (true))?\};", l)
        if m:
            out.append(dict(name=m.group(1), kind=m.group(2), size=int(m.group(3)),
                            align=int(m.group(4)), unsigned=bool(m.group(5)), line=i + 1))
    return out


def scan_argregs():
    """codegen.c 顶部的 argreg8/16/32/64 四张寄存器表。"""
    out = {}
    ls = lines("codegen.c")
    for i, l in enumerate(ls[:20]):
        m = re.match(r"static char \*argreg(\d+)\[\] = \{(.*)\};", l)
        if m:
            regs = re.findall(r'"([^"]+)"', m.group(2))
            out[m.group(1)] = dict(regs=regs, line=i + 1)
    return out


def scan_tests():
    tdir = os.path.join(REPO, "test")
    out = []
    for f in sorted(os.listdir(tdir)):
        p = os.path.join(tdir, f)
        if os.path.isfile(p) and (f.endswith(".c") or f in ("common", "driver.sh")):
            with open(p, encoding="utf-8", errors="replace") as fh:
                n = len(fh.read().splitlines())
            out.append(dict(name=f, lines=n))
    return out


def main():
    symbols = scan_symbols()
    facts = dict(
        meta=scan_meta(),
        symbols=symbols,
        structs=scan_structs(symbols),
        tokenKinds=scan_enums("chibicc.h", r"TK_\w+"),
        nodeKinds=scan_enums("chibicc.h", r"ND_\w+"),
        typeKinds=scan_enums("chibicc.h", r"TY_\w+"),
        keywords=scan_keywords(),
        puncts=scan_puncts(),
    )
    cli, ignored = scan_cli()
    facts["cliOptions"] = cli
    facts["takeArg"] = scan_take_arg()
    facts["defaults"] = scan_defaults()
    facts["constants"] = scan_constants()
    facts["exprChain"] = scan_expr_chain()
    facts["testFiles"] = scan_tests()
    facts["argregs"] = scan_argregs()
    facts["builtinTypes"] = scan_builtin_types()
    m = facts["meta"]
    m["symbolCount"] = len(symbols)
    m["structCount"] = len(facts["structs"])
    m["structFieldCount"] = sum(len(s["fields"]) for s in facts["structs"])
    m["cliCount"] = len(cli)
    m["ignoredCount"] = len([c for c in cli if c["ignored"]])
    m["keywordCount"] = len(facts["keywords"])
    m["punctCount"] = len(facts["puncts"])
    m["nodeKindCount"] = len(facts["nodeKinds"])
    m["typeKindCount"] = len(facts["typeKinds"])
    m["tokenKindCount"] = len(facts["tokenKinds"])
    m["constCount"] = len(facts["constants"])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)
    print("OK ->", OUT)
    print(json.dumps(m, ensure_ascii=False, indent=1))
    print("cli:", len(cli), "ignored:", len([c for c in cli if c["ignored"]]))
    print("exprChain:", [(e["fn"], e["line"], e["grammar"][:40]) for e in facts["exprChain"]][:5])
    print("constants:", [(c["name"], c["value"]) for c in facts["constants"]])
    print("defaults:", [(d["name"], d["value"]) for d in facts["defaults"]])


if __name__ == "__main__":
    main()
