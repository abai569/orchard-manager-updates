// 橘果取流签名热更规则 v2（宿主原语版）。
// 契约: signHeaders(query, bodyHex, ts, ticket, ctx, heads) -> 头 map
//
// v2 新增宿主原语（对标 aston resolver 的 host API，字节级运算留在宿主）：
//   ctx.sm3(text)                          -> SM3 摘要 hex
//   ctx.sha256(text)                       -> SHA-256 摘要 hex
//   ctx.md5(text)                          -> MD5 摘要 hex（text 按 UTF-8）
//   ctx.hex(text)                          -> 文本 UTF-8 字节的 hex
//   ctx.base64(hexStr)                     -> hex 字节串转 base64
//   ctx.le32(n) / ctx.be32(n)              -> 32 位整数字节的 hex
//   ctx.gorgon(query, bodyHex, ts, rnd16)  -> 取流 gorgon 重算
//   ctx.helios(ts, rnd32)                  -> 取流 helios 重算
//
// heads = 内置已算好的全部签名头（x-gorgon/x-helios/x-medusa/x-khronos/x-ladon/x-argus/...）。
// x-medusa 依赖设备身份 state，仍由宿主算好后放在 heads 里透传（脚本不接触身份）。
//
// 平台改签名时：在下方按需用原语重算/替换 heads 里的头，改本文件即可生效，无需发版。
// 本版原样返回 heads —— 等于内置签名，零行为差异，仅打通 v2 通道与验证回落。
function signHeaders(query, bodyHex, ts, ticket, ctx, heads) {
  return heads;
}
