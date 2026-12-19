"""Grounded RAG Career Advisor: local TF-IDF + skill-graph retrieval with optional free Gemini/Groq LLM reasoning."""

import json
import os
import re
import time
import urllib.error
import urllib.request

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


_STOP_WORDS = {
    'and', 'the', 'for', 'with', 'from', 'that', 'this', 'what', 'which', 'want', 'know',
    'have', 'has', 'are', 'you', 'your', 'can', 'could', 'would', 'should', 'like', 'into',
    'about', 'career', 'careers', 'role', 'roles', 'job', 'jobs', 'skill', 'skills', 'best',
    'fit', 'fits', 'me', 'my', 'any', 'some', 'more', 'good', 'need', 'find', 'suggest',
    'recommend', 'please', 'tell', 'saved', 'profile', 'experience', 'enjoy', 'building',
    'data', 'web', 'code', 'coding', 'software', 'development', 'developer', 'engineer',
    'engineering', 'basics', 'fundamentals', 'tools', 'work', 'working', 'using', 'learn',
}


def _parse_skill_tokens(skills_text):
    """Split user-entered skills text into normalized phrases and word tokens."""
    if not skills_text:
        return [], set()
    phrases = [p.strip().lower() for p in re.split(r'[,;\n]+', skills_text) if p.strip()]
    words = set()
    for phrase in phrases:
        for tok in re.findall(r'[a-z0-9#+.]+', phrase):
            if tok in _STOP_WORDS:
                continue
            if len(tok) >= 2 or tok in ('c', 'r'):
                words.add(tok)
    return phrases, words


def _skill_matches_input(skill_name, phrases, words):
    """Return True if a skill name matches the user's inputted phrases or tokens."""
    s_low = (skill_name or '').strip().lower()
    if not s_low:
        return False
    for phrase in phrases:
        if phrase == s_low:
            return True
        if len(phrase) >= 4 and len(phrase.split()) <= 4 and (phrase in s_low or s_low in phrase):
            return True
    s_tokens = {
        t for t in re.findall(r'[a-z0-9#+.]+', s_low)
        if t not in _STOP_WORDS and (len(t) >= 2 or t in ('c', 'r'))
    }
    return bool(s_tokens & words)


_CORPUS_CACHE = {'ts': 0.0, 'data': None}
_CORPUS_CACHE_TTL = 300.0


def _load_career_corpus(conn):
    """Fetch active careers + skills and pre-fit TF-IDF (cached for pooled DB connections)."""
    use_cache = hasattr(conn, '_pool')
    now = time.monotonic()
    if use_cache and _CORPUS_CACHE['data'] is not None and (now - _CORPUS_CACHE['ts']) < _CORPUS_CACHE_TTL:
        return _CORPUS_CACHE['data']

    careers = conn.execute(
        'SELECT id, name, category, description, education_level FROM careers WHERE COALESCE(is_active, 1) = 1'
    ).fetchall()
    if not careers:
        return [], {}, None, None

    skills_by_career = {}
    for row in conn.execute(
        'SELECT cs.career_id, s.name, COALESCE(cs.importance, 1) AS importance '
        'FROM career_skills cs JOIN skills s ON s.id = cs.skill_id'
    ).fetchall():
        skills_by_career.setdefault(row['career_id'], []).append(
            (row['name'], max(1, int(row['importance'] or 1)))
        )

    career_docs = []
    reqs_by_career = {}
    for ca in careers:
        cid = ca['id']
        reqs = sorted(skills_by_career.get(cid, []), key=lambda x: -x[1])
        reqs_by_career[cid] = reqs
        req_names = [r[0] for r in reqs]
        career_docs.append(
            f"{ca['name']} {ca['category'] or ''} {ca['description'] or ''} {' '.join(req_names)}"
        )

    vec = None
    doc_matrix = None
    try:
        vec = TfidfVectorizer(stop_words='english')
        doc_matrix = vec.fit_transform(career_docs)
    except ValueError:
        vec = None
        doc_matrix = None

    bundle = (careers, reqs_by_career, vec, doc_matrix)
    if use_cache:
        _CORPUS_CACHE['data'] = bundle
        _CORPUS_CACHE['ts'] = now
    return bundle


def retrieve_career_candidates(conn, skills_text, skill_hints=None, limit=15):
    """Rank active careers by weighted skill-graph overlap + TF-IDF cosine similarity."""
    phrases, words = _parse_skill_tokens(skills_text)
    if not phrases and not words:
        return []

    careers, reqs_by_career, vec, doc_matrix = _load_career_corpus(conn)
    if not careers:
        return []

    hints = skill_hints or {}
    expanded_parts = list(phrases)
    for phrase in phrases:
        for k, hint_text in hints.items():
            if phrase in k.lower() or k.lower() in phrase:
                expanded_parts.append(hint_text)
    query_doc = ' '.join(expanded_parts) if expanded_parts else skills_text

    overlap_scores = []
    matched_map = {}
    missing_map = {}

    for ca in careers:
        cid = ca['id']
        reqs = reqs_by_career.get(cid, [])
        total_weight = sum(w for _, w in reqs)
        matched = []
        missing = []
        matched_weight = 0
        for sname, weight in reqs:
            if _skill_matches_input(sname, phrases, words):
                matched.append(sname)
                matched_weight += weight
            else:
                missing.append(sname)
        overlap_scores.append((matched_weight / total_weight) if total_weight > 0 else 0.0)
        matched_map[cid] = matched
        missing_map[cid] = missing

    tfidf_scores = [0.0] * len(careers)
    if vec is not None and doc_matrix is not None:
        try:
            q_vec = vec.transform([query_doc])
            tfidf_scores = cosine_similarity(q_vec, doc_matrix).flatten().tolist()
        except ValueError:
            pass

    scored = []
    for idx, ca in enumerate(careers):
        cid = ca['id']
        combined = 0.65 * overlap_scores[idx] + 0.35 * float(tfidf_scores[idx])
        if combined <= 0.01 and not matched_map[cid]:
            continue
        match_pct = min(99, max(8, round(combined * 100)))
        scored.append({
            'id': cid,
            'name': ca['name'],
            'category': ca['category'] or '',
            'description': ca['description'] or '',
            'education_level': ca['education_level'] or '',
            'match_pct': match_pct,
            'local_score': round(combined, 4),
            'matched_skills': matched_map[cid][:5],
            'missing_skills': missing_map[cid][:4],
            'next_skill': missing_map[cid][0] if missing_map[cid] else '',
        })

    scored.sort(key=lambda item: (-item['local_score'], -len(item['matched_skills']), item['name']))
    return scored[:limit]


def _default_reason(item):
    matched = item.get('matched_skills') or []
    missing = item.get('missing_skills') or []
    if matched and missing:
        return (
            f"Matches your {', '.join(matched[:3])} skills. "
            f"Learning {missing[0]} next will strengthen your readiness for {item['name']}."
        )
    if matched:
        return f"Strong alignment with your {', '.join(matched[:3])} skills."
    if missing:
        return f"Related to your skill profile; building {missing[0]} is a great next step."
    return f"Relevant match in {item.get('category') or 'this track'} based on your skill summary."


def _build_llm_prompt(skills_text, candidates, top_k):
    compact = [
        {
            'id': c['id'],
            'name': c['name'],
            'category': c['category'],
            'matched_skills': c['matched_skills'],
            'missing_skills': c['missing_skills'],
        }
        for c in candidates
    ]
    return (
        'You are a career advisor inside CareerPath. '
        f'The user inputted these skills/interests: "{skills_text}".\n'
        f'Choose the best {min(top_k, len(candidates))} careers ONLY from the JSON candidate list below. '
        'Return strict JSON with this exact shape: '
        '{"recommendations":[{"career_id":123,"reason":"1-2 concise sentences","next_skill":"single skill"}]}.\n'
        f'Candidates: {json.dumps(compact)}'
    )


def _parse_json_response(text):
    cleaned = (text or '').strip()
    if cleaned.startswith('```'):
        cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
    return json.loads(cleaned)


def _call_gemini(prompt, api_key, timeout=8):
    model = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}'
    body = json.dumps({
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.3},
    }).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=body,
        headers={'Content-Type': 'application/json', 'User-Agent': 'CareerPath/1.0'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    text = data['candidates'][0]['content']['parts'][0]['text']
    return _parse_json_response(text)


def _call_groq(prompt, api_key, timeout=12):
    configured = os.environ.get('GROQ_MODEL', '').strip()
    candidates = [configured] if configured else []
    for fallback_model in ('openai/gpt-oss-20b', 'openai/gpt-oss-120b', 'qwen/qwen3.8-27b'):
        if fallback_model not in candidates:
            candidates.append(fallback_model)

    url = 'https://api.groq.com/openai/v1/chat/completions'
    last_err = None
    for model in candidates:
        body = json.dumps({
            'model': model,
            'messages': [{'role': 'user', 'content': prompt}],
            'response_format': {'type': 'json_object'},
            'temperature': 0.3,
        }).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {api_key}',
                'User-Agent': 'CareerPath/1.0',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            text = data['choices'][0]['message']['content']
            return _parse_json_response(text)
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code == 404:
                continue
            raise
    if last_err:
        raise last_err
    raise RuntimeError('No Groq model available')


def suggest_careers(conn, skills_text, skill_hints=None, top_k=6):
    """Run Grounded RAG: local TF-IDF + skill-graph retrieval, then optional free Gemini/Groq ranking."""
    candidates = retrieve_career_candidates(conn, skills_text, skill_hints=skill_hints, limit=15)
    if not candidates:
        return {'mode': 'local', 'suggestions': []}

    by_id = {c['id']: c for c in candidates}
    prompt = _build_llm_prompt(skills_text, candidates, top_k)

    gemini_key = os.environ.get('GEMINI_API_KEY', '').strip()
    groq_key = os.environ.get('GROQ_API_KEY', '').strip()

    llm_payload = None
    mode = 'local'
    if gemini_key:
        try:
            llm_payload = _call_gemini(prompt, gemini_key)
            mode = 'gemini'
        except Exception as exc:
            print(f'[CareerAdvisor] Gemini call failed: {exc}')
            llm_payload = None
    if llm_payload is None and groq_key:
        try:
            llm_payload = _call_groq(prompt, groq_key)
            mode = 'groq'
        except Exception as exc:
            print(f'[CareerAdvisor] Groq call failed: {exc}')
            llm_payload = None

    results = []
    seen = set()
    if isinstance(llm_payload, dict) and isinstance(llm_payload.get('recommendations'), list):
        for rec in llm_payload['recommendations']:
            if not isinstance(rec, dict):
                continue
            cid = rec.get('career_id')
            if cid in by_id and cid not in seen:
                seen.add(cid)
                item = dict(by_id[cid])
                item['reason'] = str(rec.get('reason') or _default_reason(item)).strip()
                if rec.get('next_skill'):
                    item['next_skill'] = str(rec['next_skill']).strip()
                results.append(item)

    if not results:
        mode = 'local'
        for c in candidates[:top_k]:
            item = dict(c)
            item['reason'] = _default_reason(item)
            results.append(item)

    return {'mode': mode, 'suggestions': results[:top_k]}


def _build_chat_prompt(messages, candidates, top_k):
    compact = [
        {
            'id': c['id'],
            'name': c['name'],
            'category': c['category'],
            'matched_skills': c['matched_skills'],
            'missing_skills': c['missing_skills'],
        }
        for c in candidates
    ]
    history = '\n'.join(
        f"{'User' if m.get('role') == 'user' else 'Assistant'}: {str(m.get('content') or '').strip()}"
        for m in messages[-8:]
    )
    return (
        'You are CareerPath AI, a knowledgeable, friendly assistant.\n'
        'Answer ANY question the user asks—interview preparation, coding concepts, study plans, '
        'general knowledge, or career advice—directly and thoroughly.\n'
        'ONLY include items in "recommendations" if the user is explicitly asking for career suggestions '
        'or sharing their skills/interests to find matching roles (pick ONLY from the Candidates JSON list). '
        'For interview prep, technical explanations, or general questions, set "recommendations" to [].\n'
        'Return strict JSON with this exact shape:\n'
        '{"reply":"clear helpful answer","recommendations":[{"career_id":123,"reason":"1 concise sentence","next_skill":"single skill"}]}.\n\n'
        f'Conversation:\n{history}\n\n'
        f'Candidates: {json.dumps(compact)}'
    )


def _wants_career_suggestions(text):
    """Return True when the user is asking for career matches or listing their skills."""
    low = (text or '').strip().lower()
    if not low:
        return False
    if any(k in low for k in (
        'interview', 'prepare', 'prep ', 'what is ', 'explain ', 'how does ',
        'difference between', 'why ', 'compare ',
    )):
        return False
    if any(k in low for k in (
        'suggest', 'recommend', 'fit me', 'which career', 'what career',
        'which role', 'what role', 'my skills', 'saved skills', 'i know ',
        'i have ', 'i enjoy ', 'narrow',
    )):
        return True
    # Comma-separated skill list like "Python, SQL, Excel"
    if ',' in low and len(low.split()) <= 18:
        return True
    return False


def chat_career_advisor(conn, messages, skill_hints=None, top_k=4):
    """Multi-turn Grounded RAG chatbot returning a conversational reply + real career cards."""
    user_turns = [str(m.get('content') or '').strip() for m in (messages or []) if m.get('role') == 'user']
    latest_turn = user_turns[-1] if user_turns else ''
    # Prioritize the latest user message when it contains specific skill/topic terms;
    # fall back to recent history only for short follow-ups.
    _, latest_words = _parse_skill_tokens(latest_turn)
    combined_query = latest_turn if len(latest_words) >= 2 else ' '.join(user_turns[-3:]).strip()

    greetings = {'hi', 'hello', 'hey', 'hii', 'yo', 'good morning', 'good afternoon', 'good evening'}
    if not combined_query or latest_turn.lower().strip('!.? ') in greetings and len(user_turns) == 1:
        return {
            'mode': 'local',
            'reply': (
                "Hi! Tell me what technical or soft skills you already know (for example: "
                "\"Python, SQL, Excel\" or \"HTML, CSS, JavaScript\"), plus any goals you have, "
                "and I'll suggest the best-matching CareerPath roles for you."
            ),
            'suggestions': [],
        }

    candidates = retrieve_career_candidates(conn, combined_query, skill_hints=skill_hints, limit=15)
    by_id = {c['id']: c for c in candidates}
    prompt = _build_chat_prompt(messages, candidates, top_k)

    gemini_key = os.environ.get('GEMINI_API_KEY', '').strip()
    groq_key = os.environ.get('GROQ_API_KEY', '').strip()

    llm_payload = None
    mode = 'local'
    if gemini_key:
        try:
            llm_payload = _call_gemini(prompt, gemini_key)
            mode = 'gemini'
        except Exception as exc:
            print(f'[CareerAdvisor] Gemini call failed: {exc}')
            llm_payload = None
    if llm_payload is None and groq_key:
        try:
            llm_payload = _call_groq(prompt, groq_key)
            mode = 'groq'
        except Exception as exc:
            print(f'[CareerAdvisor] Groq call failed: {exc}')
            llm_payload = None

    results = []
    seen = set()
    reply = ''
    if isinstance(llm_payload, dict):
        reply = str(llm_payload.get('reply') or '').strip()
        if isinstance(llm_payload.get('recommendations'), list):
            for rec in llm_payload['recommendations']:
                if not isinstance(rec, dict):
                    continue
                cid = rec.get('career_id')
                if cid in by_id and cid not in seen:
                    seen.add(cid)
                    item = dict(by_id[cid])
                    item['reason'] = str(rec.get('reason') or _default_reason(item)).strip()
                    if rec.get('next_skill'):
                        item['next_skill'] = str(rec.get('next_skill')).strip()
                    results.append(item)

    wants_cards = _wants_career_suggestions(latest_turn)
    if not reply and not results and candidates and wants_cards:
        mode = 'local'
        for c in candidates[:top_k]:
            item = dict(c)
            item['reason'] = _default_reason(item)
            results.append(item)

    if not reply:
        q_low = latest_turn.lower()
        if any(p in q_low for p in ('interview', 'prepare', 'prep ')):
            focus = candidates[0] if candidates else None
            skills_list = ((focus.get('matched_skills') or []) + (focus.get('missing_skills') or []))[:5] if focus else []
            skills_hint = f" Focus on {', '.join(skills_list)}." if skills_list else ''
            role_label = focus['name'] if focus else 'this role'
            reply = (
                f"Here is a practical way to prepare for a {role_label} interview:\n"
                f"1. Core fundamentals: Review the key technical concepts and tools.{skills_hint}\n"
                "2. Hands-on practice: Walk through real debugging scenarios, write clean code/queries without autocomplete, and explain your trade-offs.\n"
                "3. Projects & system thinking: Prepare 2–3 concrete examples of problems you solved, bottlenecks you fixed, and how you tested your work.\n"
                "4. Behavioral (STAR): Practice concise stories covering teamwork, handling ambiguity, and learning from a bug or failure."
            )
            results = []
        elif any(p in q_low for p in ('how to ', 'how can i', 'how do i', 'become a', 'become an', 'roadmap', 'steps to')):
            top = candidates[0] if candidates else None
            if top:
                steps = (top.get('matched_skills') or []) + (top.get('missing_skills') or [])
                steps_txt = ', '.join(steps[:5]) if steps else 'core programming, databases, and version control'
                reply = (
                    f"To become a {top['name']}, focus on these core building blocks:\n"
                    f"1. Foundation: Master {steps_txt}.\n"
                    "2. Build projects: Create 2–3 small end-to-end projects you can explain and demo.\n"
                    "3. Practice & verify: Test yourself on real problem-solving and interview questions."
                )
            else:
                reply = (
                    "Start with one core language (like Python or JavaScript), build small real projects, "
                    "learn Git and basic databases (SQL), and practice explaining your solutions clearly."
                )
            results = []
        elif results:
            top = results[0]
            matched_txt = ', '.join(top['matched_skills'][:3]) if top['matched_skills'] else 'your skill profile'
            reply = (
                f"Based on {matched_txt}, your strongest match right now is {top['name']} "
                f"({top['match_pct']}% match). Here are the top {len(results)} roles I found for you—"
                "ask me to narrow by category, or select one to start your skill gap roadmap!"
            )
        else:
            reply = (
                "I'm currently running in offline Smart Match mode, which is best at matching your skills to careers. "
                "To get full AI answers to open-ended questions, make sure your Flask server was restarted after adding GROQ_API_KEY to .env—or list your skills (like \"Python, SQL, React\") to see matching careers."
            )

    return {'mode': mode, 'reply': reply, 'suggestions': results[:top_k]}
