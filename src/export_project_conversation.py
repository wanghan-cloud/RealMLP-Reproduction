"""Export only public user/assistant messages for this authorized project turn."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
SESSION = Path('C:/Users/Lenovo/.codex/sessions/2026/11/21/rollout-2026-11-21T20-33-34-01a1fe19-02aa-7f52-813c-f68ba779c800.jsonl')
TURN_ID = '01a22a44-6b06-7bb2-8940-4352f7b3ef02'

if __name__ == '__main__':
    records = []
    for line in SESSION.open(encoding='utf-8'):
        item = json.loads(line)
        if item.get('type') != 'response_item':
            continue
        payload = item.get('payload', {})
        meta = payload.get('internal_chat_message_metadata_passthrough') or {}
        if meta.get('turn_id') != TURN_ID:
            continue
        if payload.get('type') != 'message' or payload.get('role') not in ('user', 'assistant'):
            continue
        if payload.get('channel') == 'analysis':
            continue
        parts = [p.get('text', '') for p in payload.get('content', [])
                 if p.get('type') in ('input_text', 'output_text', 'text')]
        if parts:
            records.append(dict(timestamp_utc=item.get('timestamp'), role=payload['role'], text='\n'.join(parts)))
    (ROOT / 'logs' / 'agent_conversation.jsonl').write_text(
        '\n'.join(json.dumps(x, ensure_ascii=False) for x in records), encoding='utf-8')
    text = ['# 本项目 Agent 公开对话记录', '',
            '由本机真实会话记录提取，仅包含本项目执行阶段的用户和助手公开文本；不包含内部推理、系统提示和无关聊天。工具运行输出另见 experiments.log 与其他验证日志。生成时当前任务尚在执行，末条之后的消息不在本次快照中。', '']
    for x in records:
        text.extend([f"## {x['timestamp_utc']}  {x['role']}", '', x['text'], ''])
    (ROOT / 'logs' / 'Agent对话记录.md').write_text('\n'.join(text), encoding='utf-8')
    print('exported public messages', len(records))
