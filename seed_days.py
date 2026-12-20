"""Day 4 ~ Day 14 seed content for the 2주 토익 RC 3초컷 함정 챌린지 · 1기.

Same schema as Day 1–3 in app.py:
    day, week, topic, title, summary, locked, upcoming, assignment_prompt,
    note_md, quiz[...], attachment{type: note}, updated_at

Weekday days (4, 5, 6, 8, 9, 10, 11, 12, 13): 10 questions each
    (warmup 3 + drill 7) with a 5-pair 짝꿍 노트.
Weekend mock exams (7, 14): 20 questions each with a 5-pair 총복습 노트.

All Day 4–14 content stays locked (preview) until the operator opens it.
"""

from __future__ import annotations


def _q(qid, section, trap, stem, options, answer, cut, explain):
    return {
        "id": qid,
        "section": section,
        "trap": trap,
        "stem": stem,
        "options": options,
        "answer": answer,
        "cut": cut,
        "explain": explain,
    }


# ---------------------------------------------------------------------------
# Day 4 · 분사 함정 (-ing vs -ed, 분사구문)
# ---------------------------------------------------------------------------

def day4():
    note = """# Day 4 · 분사 한 끗 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. interesting (흥미로운) vs interested (흥미를 느끼는)
   - The seminar was interesting. (세미나가 흥미롭다) / Guests are interested in the offer. (손님이 관심 있다)
   - be interested in ~ = ~에 관심이 있다
   - 3초컷: 사람이 느끼면 interested, 대상이 흥미를 주면 interesting

2. satisfying (만족스러운) vs satisfied (만족한)
   - a satisfying result (만족스러운 결과) / be satisfied with ~ (~에 만족하다)
   - 3초컷: 사람 주어 + be satisfied with, 만족감을 주는 대상은 satisfying

3. encouraging (고무적인) vs encouraged (고무된)
   - encouraging sales figures (고무적인 판매 수치) / be encouraged to do (~하도록 고무되다)
   - 3초컷: 사람이 용기를 얻으면 encouraged, 분위기·수치는 encouraging

4. disappointing (실망스러운) vs disappointed (실망한)
   - disappointing earnings (실망스러운 실적) / be disappointed with ~ (~에 실망하다)
   - 3초컷: 사람의 감정은 -ed, 원인·대상은 -ing

5. concerning (걱정되는·~에 관하여) vs concerned (걱정하는)
   - a concerning trend (걱정스러운 추세) / be concerned about ~ / questions concerning the policy
   - 3초컷: 사람이 걱정하면 concerned, 걱정을 주는 대상이나 '~에 관한'은 concerning

## 분사구문 3초컷 공식
- 주어가 '하는' 일 → -ing (Following the guide, ...)
- 주어가 '당하는' 일 → -ed (Located near the airport, ... / Based on the data, ... / Written in 1998, ...)
- be located / be based / be written / be founded → 분사구문은 Located / Based / Written / Founded

## 셀프 체크
- "흥미로운 세미나" → interesting / "관심 있는 고객" → interested
- "만족스러운 결과" → satisfying / "고객은 만족했다" → be satisfied with
- "실망스러운 실적" → disappointing / "실망한 직원" → disappointed
- "~에 관한 질문" → questions concerning
- "공항 근처에 위치한" → Located near the airport
"""
    quiz = [
        _q(
            "d4q1", "warmup", "사물이 주는 감정 · 오답률 71%",
            "The seminar on investment strategies was so _______ that many attendees stayed after the session to ask questions.",
            ["interest", "interesting", "interested", "interestingly"], 1,
            "세미나가 '흥미롭게 만드는' 대상 → interesting(-ing). 사람이 느끼면 interested.",
            "be so ___ that 구문에서 세미나(seminar)가 참석자들에게 흥미를 주는 대상이므로 현재분사 interesting(B)이 정답입니다. interested는 사람이 '흥미를 느끼는' 상태를 나타내고, interest는 명사·동사, interestingly는 부사입니다. 따라서 interesting(B)이 정답입니다.",
        ),
        _q(
            "d4q2", "warmup", "사람이 느끼는 감정 · 오답률 64%",
            "Several clients were _______ in the extended warranty program before the promotion ended.",
            ["interest", "interesting", "interested", "interestingly"], 2,
            "be interested in = ~에 관심이 있다. 주어가 사람·고객이면 -ed.",
            "be interested in은 '~에 관심이 있다'는 굳어진 표현입니다. 주어 Several clients(고객들)가 관심을 느끼는 사람들이므로 과거분사 interested(C)가 정답입니다. interesting은 사물·상황이 '흥미로운'이라는 뜻이고, interest는 동사·명사, interestingly는 부사입니다. 따라서 interested(C)가 정답입니다.",
        ),
        _q(
            "d4q3", "warmup", "be satisfied with · 오답률 68%",
            "The manager was _______ with the quality of the prototype and approved mass production immediately.",
            ["satisfy", "satisfying", "satisfactory", "satisfied"], 3,
            "be satisfied with = ~에 만족하다. 주어가 사람이면 -ed.",
            "be satisfied with는 '~에 만족하다'라는 표현으로, 주어 The manager(사람)가 만족을 느끼는 주체이므로 satisfied(D)가 정답입니다. satisfying은 '만족스러운' 대상, satisfactory는 '만족스러운·충분한'이라는 형용사, satisfy는 '만족시키다'라는 동사입니다. 따라서 satisfied(D)가 정답입니다.",
        ),
        _q(
            "d4q4", "drill", "encouraging vs encouraged · 오답률 63%",
            "The survey results were not _______ enough to convince the board to approve the expansion.",
            ["encourage", "encouraging", "encouraged", "encouragingly"], 1,
            "결과·수치가 '고무적인' → encouraging(-ing). 사람이 '고무된'은 encouraged.",
            "설문 결과(results)가 이사회를 설득할 만큼 '고무적인'지 말하는 문맥이므로 현재분사 encouraging(B)이 정답입니다. encouraged는 사람이 '고무된, 용기를 얻은' 상태를 나타냅니다. encourage는 동사, encouragingly는 부사입니다. 따라서 encouraging(B)이 정답입니다.",
        ),
        _q(
            "d4q5", "drill", "be encouraged to do · 오답률 60%",
            "New employees are often _______ to suggest improvements during their first month on the job.",
            ["encourage", "encouraging", "encouraged", "encouragement"], 2,
            "be encouraged to + 동사원형 = ~하도록 고무되다. 주어가 사람.",
            "be encouraged to do는 '~하도록 장려되다, 고무되다'라는 표현입니다. 주어 New employees(사람)가 용기를 얻는 대상이므로 과거분사 encouraged(C)가 정답입니다. encouraging은 사물이 '고무적인'이라는 뜻이고, encourage는 동사, encouragement는 명사입니다. 따라서 encouraged(C)가 정답입니다.",
        ),
        _q(
            "d4q6", "drill", "실망스러운 실적 · 오답률 65%",
            "The company reported _______ fourth-quarter earnings, which fell well below analysts' expectations and caused the stock to fall.",
            ["disappoint", "disappointing", "disappointed", "disappointment"], 1,
            "실적·결과가 '실망스러운' → disappointing(-ing). 사람이 '실망한'은 disappointed.",
            "명사 earnings(실적)를 꾸미며 '실망스러운'이라는 뜻이 필요한 자리이므로 현재분사 disappointing(B)이 정답입니다. disappointed는 사람이 '실망한' 상태를 나타내고, disappoint는 동사, disappointment는 명사입니다. 따라서 disappointing(B)이 정답입니다.",
        ),
        _q(
            "d4q7", "drill", "be disappointed with · 오답률 62%",
            "Customers were clearly _______ with the long delivery delay, and many asked for refunds.",
            ["disappoint", "disappointing", "disappointed", "disappointedly"], 2,
            "사람 주어 + be disappointed with = ~에 실망한.",
            "주어 Customers(사람들)가 배송 지연에 실망을 느끼는 주체이므로 과거분사 disappointed(C)가 정답입니다. with와 함께 be disappointed with(~에 실망하다) 패턴을 이룹니다. disappointing은 대상이 '실망스러운'이라는 뜻이고, disappoint는 동사, disappointedly는 부사입니다. 따라서 disappointed(C)가 정답입니다.",
        ),
        _q(
            "d4q8", "drill", "concerned views · 오답률 61%",
            "Economists have expressed _______ views about the rapid rise in housing prices.",
            ["concern", "concerning", "concerned", "concernedly"], 2,
            "사람(Economists)이 '걱정하는' → concerned. 대상이 '걱정되는'은 concerning.",
            "Economists(사람들)가 주택 가격 급등에 대해 '걱정하는' 시각을 표했다는 문맥이므로 과거분사 concerned(C)가 정답입니다. concerning은 사물이 '걱정스러운'이라는 뜻이거나 '~에 관하여'라는 전치사로 쓰입니다. concern은 동사·명사, concernedly는 부사입니다. 따라서 concerned(C)가 정답입니다.",
        ),
        _q(
            "d4q9", "drill", "전치사 concerning · 오답률 58%",
            "Please direct any questions _______ the new overtime policy to the human resources department.",
            ["concern", "concerning", "concerned", "to concern"], 1,
            "'~에 관한' = 전치사 concerning. 명사 뒤에서 꾸미는 자리.",
            "명사 questions 뒤에서 '~에 관한'이라는 뜻으로 명사를 꾸미는 전치사 concerning(B)이 정답입니다. concerning은 '걱정되는'이라는 분사 형용사로도 쓰이지만, 여기서는 questions concerning(~에 관한 질문) 구조의 전치사입니다. concerned는 '걱정하는' 형용사, concern은 동사·명사, to concern은 부정사입니다. 따라서 concerning(B)이 정답입니다.",
        ),
        _q(
            "d4q10", "drill", "분사구문 수동 · 오답률 66%",
            "_______ near the international airport, the hotel is a popular choice for business travelers on tight schedules.",
            ["Locate", "Located", "Locating", "To locate"], 1,
            "호텔이 '위치해진' → 과거분사 Located. be located in/near.",
            "분사구문의 주어 the hotel이 공항 근처에 '위치해 있는' 수동 관계이므로 과거분사 Located(B)가 정답입니다. be located near/in(~에 위치하다)로 쓰이는 수동 표현을 분사구문으로 줄인 형태입니다. Locating은 능동의 현재분사, Locate는 동사 원형, To locate는 부정사입니다. 따라서 Located(B)가 정답입니다.",
        ),
    ]
    return {
        "topic": "분사 함정",
        "title": "분사 한 끗: -ing vs -ed 5쌍",
        "summary": "-ing(능동·대상)와 -ed(수동·사람)를 가르는 분사 형용사 5쌍과 분사구문의 주체를 확인해, Part 5 분사 문제를 3초 만에 끊는 날입니다.",
        "assignment_prompt": "오늘 배운 분사 짝 1쌍을 골라 '-ing는 능동, -ed는 수동' 기준을 예문과 함께 한 줄로 적어 보세요.",
        "note_title": "Day 4 짝꿍 노트 · 분사 한 끗 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 5 · 혼동 동사 (목적어 유무)
# ---------------------------------------------------------------------------

def day5():
    note = """# Day 5 · 혼동 동사 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. raise (타동사: ~을 올리다·인상하다) vs rise (자동사: 오르다)
   - The bank raised interest rates. (목적어 있음) / Prices rose sharply. (목적어 없음)
   - raise a question (질문을 제기하다) / raise awareness (인식을 높이다)
   - 3초컷: 뒤에 '~을' 목적어가 있으면 raise, 없으면 rise

2. lay (타동사: ~을 놓다·두다) vs lie (자동사: 눕다·놓여 있다)
   - Lay the files on the desk. / The files are lying on the desk.
   - lay–laid–laid (놓다) vs lie–lay–lain (놓여 있다), lie–lied–lied (거짓말하다)
   - 3초컷: '~을 놓다'면 lay, 스스로 놓여 있으면 lie

3. set (타동사: ~을 두다·설정하다) vs sit (자동사: 앉다)
   - set the alarm / set a deadline / The files are sitting on the desk.
   - 3초컷: 목적어를 받으면 set, 사람이 앉으면 sit

4. borrow (~을 빌리다) vs lend (~에게 빌려주다)
   - borrow a book from the library / lend a book to a friend
   - lend–lent–lent / borrow + from, lend + to
   - 3초컷: from이면 borrow, to이면 lend

5. remind (~에게 상기시키다) vs remember (~을 기억하다)
   - remind A of B / remind A to do / remember the password
   - 3초컷: 사람 목적어 뒤에 of·to가 오면 remind, '내가 기억'하면 remember

## 셀프 체크
- "금리를 올리다" → raise / "금리가 오르다" → rise
- "파일을 책상에 놓다" → lay / "파일이 놓여 있다" → lie
- "경보를 설정하다" → set
- "도서관에서 빌리다" → borrow / "친구에게 빌려주다" → lend
- "회의 시간을 상기시키다" → remind Ms. Park of the meeting time
"""
    quiz = [
        _q(
            "d5q1", "warmup", "타동사 raise · 오답률 69%",
            "The central bank announced plans to _______ interest rates by a quarter-point next month.",
            ["raise", "rise", "arise", "be risen"], 0,
            "뒤에 목적어 interest rates → 타동사 raise. 목적어가 없으면 rise.",
            "to 뒤에 동사 원형이 오는 자리이며, 뒤에 목적어 interest rates(금리를)가 있으므로 타동사 raise(A)가 정답입니다. rise는 자동사로 목적어를 받지 못하고, arise는 '발생하다', be risen은 수동태로 어색합니다. '금리를 인상하다'는 raise interest rates로 기억하세요. 따라서 raise(A)가 정답입니다.",
        ),
        _q(
            "d5q2", "warmup", "자동사 rise · 오답률 63%",
            "Housing prices in the city are expected to _______ sharply during the second half of the year.",
            ["raise", "rise", "arise", "lift"], 1,
            "목적어 없는 '오르다' → 자동사 rise. '~을 올리다'는 raise.",
            "주어 Housing prices 뒤에 목적어 없이 '오르다'라는 뜻이 필요하므로 자동사 rise(B)가 정답입니다. raise는 타동사라 목적어가 필요하고, arise는 '일어나다·발생하다', lift는 '~을 들어 올리다'라는 타동사입니다. 따라서 rise(B)가 정답입니다.",
        ),
        _q(
            "d5q3", "warmup", "타동사 lay · 오답률 67%",
            "Before leaving for the conference, please make sure to _______ your presentation files on the front desk.",
            ["lie", "lay", "lain", "lying"], 1,
            "뒤에 목적어 your files → '~을 놓다' lay. '눕다·놓여 있다'는 lie.",
            "to 뒤에 동사 원형이 오고, 목적어 your presentation files(발표 파일을)가 바로 뒤에 있으므로 타동사 lay(B)가 정답입니다. lie는 자동사로 '눕다·놓여 있다'라는 뜻이고, lain은 lie의 과거분사, lying은 현재분사입니다. '~을 놓다'는 lay–laid–laid로 익히세요. 따라서 lay(B)가 정답입니다.",
        ),
        _q(
            "d5q4", "drill", "자동사 lie · 오답률 64%",
            "Several confidential documents were found _______ on a table in the empty meeting room.",
            ["laid", "lain", "lying", "laying"], 2,
            "문서가 스스로 '놓여 있는' 상태 → lying. '~을 놓아둔'은 laid.",
            "find + 목적어 + 현재분사 구문으로, 문서들이 탁자 위에 '놓여 있는' 상태를 나타내야 하므로 자동사 lie의 현재분사 lying(C)이 정답입니다. laid는 '~을 놓았다'는 타동사의 과거분사, lain은 lie의 과거분사, laying은 '~을 놓는 중인'이라는 타동사 lay의 현재분사입니다. 따라서 lying(C)이 정답입니다.",
        ),
        _q(
            "d5q5", "drill", "타동사 set · 오답률 61%",
            "The supervisor asked the technician to _______ the alarm system before testing the fire doors.",
            ["sit", "seat", "set", "settle"], 2,
            "'~을 설정하다·두다' → 타동사 set. '앉다'는 sit.",
            "to 뒤에 동사 원형이 오고 목적어 the alarm system(경보 시스템을)이 있으므로 '설정하다·두다'라는 타동사 set(C)이 정답입니다. sit은 자동사 '앉다', seat는 '~을 앉히다'라는 타동사, settle은 '정착하다·해결하다'라는 뜻입니다. 따라서 set(C)이 정답입니다.",
        ),
        _q(
            "d5q6", "drill", "borrow vs lend · 오답률 66%",
            "Visitors are welcome to _______ reference books from the company library for up to two weeks.",
            ["borrow", "lend", "rent", "loan"], 0,
            "from the library = '빌리다' → borrow. '빌려주다'는 lend.",
            "도서관에서(from the company library) 책을 '빌리다'라는 문맥이므로 borrow(A)가 정답입니다. lend는 '~에게 빌려주다'(lend a book to someone)로 방향이 반대이고, rent는 보통 돈을 내고 임대하다, loan은 '대출금·대출하다'로 주로 쓰입니다. from이 보이면 borrow로 기억하세요. 따라서 borrow(A)가 정답입니다.",
        ),
        _q(
            "d5q7", "drill", "lend + 사람 + 사물 · 오답률 62%",
            "The bank agreed to _______ the small business an additional 50 million won for equipment upgrades.",
            ["borrow", "lend", "owe", "rent"], 1,
            "은행이 사업체'에게' 빌려주다 → lend A B. '빌리다'는 borrow.",
            "은행이 그 사업체에게 추가 자금을 '빌려주다'라는 문맥이고, lend + 사람 + 사물(lend the business an additional 50 million won) 구조이므로 lend(B)가 정답입니다. borrow는 '빌리다'로 주어가 받는 쪽일 때 쓰며, owe는 '빚지다', rent는 '임대하다'입니다. 따라서 lend(B)가 정답입니다.",
        ),
        _q(
            "d5q8", "drill", "remind A of B · 오답률 68%",
            "Please _______ Ms. Park of the meeting time change before she leaves the office.",
            ["remember", "remind", "recall", "memorize"], 1,
            "사람 목적어 + of → remind A of B (~에게 상기시키다).",
            "remind A of B는 'A에게 B를 상기시키다'라는 표현으로, 사람 목적어 Ms. Park과 전치사 of가 함께 있으므로 remind(B)가 정답입니다. remember는 '기억하다', recall은 '회상하다·기억해내다', memorize는 '암기하다'라는 뜻으로 모두 직접 목적어를 받습니다. 따라서 remind(B)가 정답입니다.",
        ),
        _q(
            "d5q9", "drill", "remember vs remind · 오답률 60%",
            "I can't _______ where I left the spare office key after the meeting.",
            ["remind", "remember", "memorize", "recall to"], 1,
            "'내가 기억하다' → remember. '~에게 상기시키다'는 remind.",
            "주어 I가 열쇠를 어디에 두었는지 '기억하다'라는 문맥이므로 remember(B)가 정답입니다. remind는 '~에게 상기시키다'로 사람 목적어가 필요하며, memorize는 '암기하다', recall to는 어색한 표현입니다. 내가 기억하는 것은 remember, 남에게 알려주는 것은 remind로 구별하세요. 따라서 remember(B)가 정답입니다.",
        ),
        _q(
            "d5q10", "drill", "raise vs arouse · 오답률 59%",
            "The new filing cabinet is too heavy to _______ on the top shelf without help.",
            ["raise", "rise", "arise", "arouse"], 0,
            "무거운 캐비닛을 '들어 올리다' → 타동사 raise.",
            "to 뒤에 동사 원형이 오고 목적어 the new filing cabinet이 앞에 있으므로 '들어 올리다'라는 타동사 raise(A)가 정답입니다. rise는 자동사, arise는 '발생하다', arouse는 '감정을 불러일으키다'로 주로 감정·관심을 목적어로 받습니다. 따라서 raise(A)가 정답입니다.",
        ),
    ]
    return {
        "topic": "혼동 동사",
        "title": "목적어 하나로 갈리는 혼동 동사 5쌍",
        "summary": "raise vs rise, lay vs lie, set vs sit, borrow vs lend, remind vs remember — 목적어 유무와 방향 하나로 갈리는 혼동 동사를 10문항으로 완전히 분리합니다.",
        "assignment_prompt": "오늘 배운 혼동 동사 중 목적어 유무로 갈리는 짝 1개를 골라 실제 문장으로 한 줄 적어 보세요.",
        "note_title": "Day 5 짝꿍 노트 · 혼동 동사 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 6 · 부사 함정 (hard/hardly, late/lately, near/nearly, high/highly, most/mostly)
# ---------------------------------------------------------------------------

def day6():
    note = """# Day 6 · 부사 한 끗 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. hard (열심히·세게) vs hardly (거의 ~않다)
   - work hard / It hardly matters. / hardly any time
   - 3초컷: '열심히'면 hard, '거의 ~않다'면 hardly

2. late (늦게) vs lately (최근에)
   - arrive late / Have you seen him lately?
   - 3초컷: '늦게'면 late, '최근에'면 lately

3. near (가까이) vs nearly (거의)
   - stay near the entrance / nearly finished
   - 3초컷: '가까이'면 near, '거의'면 nearly

4. high (높이) vs highly (매우·높이 평가하여)
   - fly high / highly recommend / be highly regarded
   - 3초컷: 눈에 보이는 높이는 high, '매우·대단히'면 highly

5. most (가장) vs mostly (대부분·주로)
   - the most popular / mostly based on facts
   - 3초컷: '가장'이면 most, '대부분'이면 mostly

## 셀프 체크
- "열심히 일하다" → work hard / "거의 없다" → hardly any
- "늦게 도착하다" → arrive late / "최근에" → lately
- "거의 끝났다" → nearly finished
- "매우 추천하다" → highly recommend
- "대부분 ~이다" → be mostly
"""
    quiz = [
        _q(
            "d6q1", "warmup", "hard vs hardly · 오답률 70%",
            "The team worked _______ to complete the client's order before the holiday weekend.",
            ["hard", "hardly", "hardy", "hardness"], 0,
            "'열심히 일하다' → work hard. hardly는 '거의 ~않다'.",
            "동사 worked를 꾸미며 '열심히'라는 뜻이 필요한 자리이므로 hard(A)가 정답입니다. hardly는 '거의 ~않다'라는 부정의 뜻이라 '주말 전에 주문을 끝내려고 거의 일하지 않았다'가 되어 문맥과 정반대입니다. hardy는 '강인한' 형용사, hardness는 명사입니다. 따라서 hard(A)가 정답입니다.",
        ),
        _q(
            "d6q2", "warmup", "hardly = 거의 ~않다 · 오답률 66%",
            "The company's sales have _______ recovered from the drop caused by the supply shortage.",
            ["hard", "hardly", "harder", "hardest"], 1,
            "'거의 회복하지 못했다' → hardly recovered. hard는 '열심히·세게'.",
            "공급 부족으로 인한 매출 하락에서 '거의 회복하지 못했다'라는 문맥이 자연스러우므로 '거의 ~않다'라는 뜻의 hardly(B)가 정답입니다. hard는 '열심히·세게'라는 부사, harder와 hardest는 비교급·최상급입니다. 부정의 의미를 살리는 hardly를 기억하세요. 따라서 hardly(B)가 정답입니다.",
        ),
        _q(
            "d6q3", "warmup", "late vs lately · 오답률 65%",
            "Ms. Park arrived _______ to the presentation because her train was delayed for thirty minutes.",
            ["late", "lately", "later", "latest"], 0,
            "'늦게 도착하다' → arrived late. lately는 '최근에'.",
            "기차가 30분 지연되어 발표에 '늦게' 도착했다는 문맥이므로 late(A)가 정답입니다. lately는 '최근에'라는 뜻이라 문맥에 맞지 않습니다. later는 '나중에', latest는 '가장 최근의·최신의'라는 뜻입니다. 따라서 late(A)가 정답입니다.",
        ),
        _q(
            "d6q4", "drill", "lately = 최근에 · 오답률 60%",
            "Have you had a chance to review the revised contract _______?",
            ["late", "lately", "later", "hardly"], 1,
            "현재완료 + '최근에' → lately. '늦게'는 late.",
            "현재완료 Have you had와 함께 '최근에, 요즘'이라는 뜻이 필요한 자리이므로 lately(B)가 정답입니다. late는 '늦게', later는 '나중에', hardly는 '거의 ~않다'라는 뜻입니다. lately는 recently와 바꿔 쓸 수 있다고 기억하세요. 따라서 lately(B)가 정답입니다.",
        ),
        _q(
            "d6q5", "drill", "near vs nearly · 오답률 63%",
            "The two offices are _______ enough that employees can walk between them in five minutes.",
            ["near", "nearly", "nearby", "nearest"], 0,
            "enough 앞 '가까운' → near. nearly는 '거의'.",
            "enough가 뒤에서 형용사·부사를 꾸미는 구조로, 두 사무실이 걸어갈 수 있을 만큼 '가까운' 위치에 있다는 뜻이므로 near(A)가 정답입니다. nearly는 '거의'라는 부사라 '충분히 거의'라는 어색한 의미가 됩니다. nearby는 '근처에·인근의', nearest는 최상급입니다. 따라서 near(A)가 정답입니다.",
        ),
        _q(
            "d6q6", "drill", "nearly = 거의 · 오답률 68%",
            "The construction project is _______ complete, and the building should open to tenants next month.",
            ["near", "nearly", "nearby", "nearer"], 1,
            "형용사 complete 앞 '거의' → nearly. '가까이'는 near.",
            "형용사 complete(완료된)를 꾸미며 '거의'라는 뜻이 필요한 자리이므로 nearly(B)가 정답입니다. near는 '가까이'라는 부사·전치사·형용사이고, nearby는 '근처에', nearer는 비교급입니다. almost와 바꿔 쓸 수 있는 nearly로 기억하세요. 따라서 nearly(B)가 정답입니다.",
        ),
        _q(
            "d6q7", "drill", "highly = 매우 · 오답률 64%",
            "The airline is _______ recommended by business travelers for its punctual service and spacious seats.",
            ["high", "highly", "higher", "highest"], 1,
            "recommend 앞 '매우·높이' → highly. 눈에 보이는 높이는 high.",
            "과거분사 recommended를 꾸미며 '매우, 높이'라는 추상적인 뜻이 필요한 자리이므로 highly(B)가 정답입니다. high는 물리적으로 '높이'라는 부사로 쓰여 '높게 추천받다'라는 어색한 의미가 되고, higher·highest는 비교급·최상급입니다. 따라서 highly(B)가 정답입니다.",
        ),
        _q(
            "d6q8", "drill", "high = 높이 · 오답률 59%",
            "The drone can fly _______ above the construction site to capture aerial images.",
            ["high", "highly", "higher than", "height"], 0,
            "물리적 '높이' 날다 → fly high. '매우'는 highly.",
            "동사 fly를 꾸미며 물리적인 높이를 나타내므로 high(A)가 정답입니다. highly는 '매우·높이 평가하여'라는 추상적인 뜻이라 '매우 날다'가 되어 어색합니다. higher than은 비교급(뒤에 비교 대상 필요), height는 명사입니다. 따라서 high(A)가 정답입니다.",
        ),
        _q(
            "d6q9", "drill", "mostly = 대부분 · 오답률 62%",
            "The training materials are _______ based on actual customer service cases handled last year.",
            ["most", "mostly", "almost", "much"], 1,
            "'대부분·주로 ~이다' → mostly. '가장'은 most.",
            "교육 자료가 '대부분' 작년 고객 응대 사례를 바탕으로 한다는 뜻이므로 mostly(B)가 정답입니다. most는 '가장'이라는 최상급 또는 '대부분의'라는 한정사로 쓰여 문맥에 맞지 않고, almost는 '거의'라는 뜻으로 '거의 ~을 바탕으로 한다'가 되어 어색합니다. much는 '매우·많이'라는 뜻입니다. 따라서 mostly(B)가 정답입니다.",
        ),
        _q(
            "d6q10", "drill", "most + 형용사 = 최상급 · 오답률 55%",
            "This year's survey showed that customer satisfaction is the _______ important factor for repeat purchases.",
            ["most", "mostly", "almost", "nearly"], 0,
            "the ___ important = 최상급 → most. '대부분'은 mostly.",
            "the ___ important라는 최상급 구조에서 형용사 important 앞에는 most(A)가 와야 합니다. mostly는 '대부분', almost와 nearly는 '거의'라는 뜻으로 최상급을 만들지 못합니다. 따라서 most(A)가 정답입니다.",
        ),
    ]
    return {
        "topic": "부사 함정",
        "title": "형용사와 모양이 같은 부사 5쌍",
        "summary": "hard vs hardly, late vs lately, near vs nearly, high vs highly, most vs mostly — 뜻이 뒤집히거나 미묘하게 갈리는 부사 5쌍을 문맥으로 구별합니다.",
        "assignment_prompt": "뜻이 완전히 달라지는 부사 짝 1개를 골라 혼동하기 쉬운 예문과 함께 한 줄로 적어 보세요.",
        "note_title": "Day 6 짝꿍 노트 · 부사 한 끗 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 7 · 1주차 누적 모의고사 (20문항)
# ---------------------------------------------------------------------------

def day7():
    note = """# Day 7 · 1주차 누적 모의고사 총복습 노트 5쌍

## 오늘의 3초컷 5쌍 (Day 1–6 총정리)
1. complimentary (무료의) vs complementary (상호 보완적인)
   - complimentary shuttle = 무료 셔틀 / complementary skills = 서로 보완하는 기술
   - 3초컷: 공짜는 complimentary(i), 짝꿍은 complementary(e)

2. economic (경제의) vs economical (비용이 절약되는)
   - economic growth / more economical than = 절약되는
   - 3초컷: more + ___ + than 비용 절감 문맥 → economical

3. respective (각자의) vs respectful (존경하는) vs respectable (존경할 만한)
   - their respective departments / be respectful toward / a respectable reputation
   - 3초컷: '각자의'는 respective, '예의 바른'은 respectful, '존경할 만한'은 respectable

4. interesting (흥미로운) vs interested (흥미를 느끼는)
   - The workshop was interesting. / Clients are interested in the program.
   - 3초컷: 대상이 흥미를 주면 -ing, 사람이 느끼면 -ed

5. raise (타동사: ~을 올리다) vs rise (자동사: 오르다)
   - raise the bus fare / prices rise
   - 3초컷: 목적어가 있으면 raise, 없으면 rise

## 모의고사 풀이 순서 3초컷
- 빈칸 앞뒤의 '품사 자리' → '목적어 유무' → '뜻' 순으로 먼저 확인
- 찜찜한 선택지는 1번 규칙으로 탈락시킨다: 공짜 i, 절약 economical, 각자 respective

## 셀프 체크
- "무료 셔틀" → complimentary / "보완하는" → complementary
- "절약되는 조명" → economical
- "각자의 분야" → respective
- "흥미로운 워크숍" → interesting
- "요금을 인상하다" → raise
"""
    quiz = [
        _q(
            "d7q1", "drill", "철자 한 끗 · 오답률 71%",
            "Guests staying at the Grand Hotel receive a _______ shuttle service to the airport every hour.",
            ["complementary", "complimentary", "compliance", "complicated"], 1,
            "무료 서비스 → i가 들어간 complimentary. '보완'은 complementary(e).",
            "호텔 투숙객이 무료로 공항 셔틀을 이용한다는 문맥이므로 '무료의'라는 뜻의 complimentary(B)가 정답입니다. complementary는 '상호 보완적인'이라는 뜻이라 무료 서비스와 맞지 않습니다. compliance는 '준수', complicated는 '복잡한'입니다. 공짜는 complimentary(i)로 기억하세요. 따라서 complimentary(B)가 정답입니다.",
        ),
        _q(
            "d7q2", "drill", "a/o 한 끗 · 오답률 65%",
            "The board decided to _______ the merger proposal after reviewing the financial projections.",
            ["adapt", "adopt", "adept", "adoptive"], 1,
            "제안을 '채택하다' → adopt. '적응하다'는 adapt to.",
            "합병 제안을 '채택하다'라는 뜻이므로 타동사 adopt(B)가 정답입니다. adapt는 '적응하다·각색하다'로 보통 adapt to(~에 적응하다)로 쓰이고, adept는 '능숙한' 형용사, adoptive는 '입양의'라는 뜻입니다. 따라서 adopt(B)가 정답입니다.",
        ),
        _q(
            "d7q3", "drill", "economical = 절약되는 · 오답률 68%",
            "The new energy-saving lighting system is more _______ than traditional bulbs because it uses half the electricity.",
            ["economy", "economic", "economical", "economically"], 2,
            "more ___ than + 전기 절약 → economical. '경제의'는 economic.",
            "전기를 절반만 사용한다는 비용 절감 문맥이므로 '비용이 절약되는'이라는 뜻의 economical(C)이 정답입니다. economic은 '경제의', economy는 명사 '경제', economically는 부사입니다. more ___ than은 형용사 자리입니다. 따라서 economical(C)가 정답입니다.",
        ),
        _q(
            "d7q4", "drill", "조동사 must + 동사원형 · 오답률 66%",
            "All suppliers must _______ with the company's revised environmental standards by next March.",
            ["comply", "compliant", "compliance", "complied"], 0,
            "must 뒤 동사 원형 + with → comply. in compliance with는 명사.",
            "조동사 must 뒤에는 동사 원형이 와야 하고, with와 함께 '~을 준수하다'라는 뜻의 comply(A)가 정답입니다. compliant는 '준수하는' 형용사, compliance는 명사, complied는 과거형·과거분사입니다. 따라서 comply(A)가 정답입니다.",
        ),
        _q(
            "d7q5", "drill", "respective = 각자의 · 오답률 64%",
            "After the workshops, each participant received a certificate listing his or her _______ areas of certification.",
            ["respectful", "respectable", "respective", "respecting"], 2,
            "증서에 적힌 참가자 '각자의' 인증 분야 → respective.",
            "각 참가자가 자신의 '각자의' 인증 분야가 적힌 증서를 받았다는 문맥이므로 respective(C)가 정답입니다. respectful은 '존경하는·예의 바른', respectable은 '존경할 만한', respecting은 전치사 '~에 관하여'입니다. 따라서 respective(C)가 정답입니다.",
        ),
        _q(
            "d7q6", "drill", "sensible = 현명한 · 오답률 61%",
            "It would be more _______ to confirm the delivery date in writing before making the full payment.",
            ["sensitive", "sensible", "senseless", "sensory"], 1,
            "'현명한 판단' → sensible. '민감한'은 sensitive.",
            "전액 결제 전에 배송 날짜를 서면으로 확인하는 것이 '현명한' 일이라는 문맥이므로 sensible(B)이 정답입니다. sensitive는 '민감한', senseless는 '어리석은', sensory는 '감각의'라는 뜻입니다. 따라서 sensible(B)이 정답입니다.",
        ),
        _q(
            "d7q7", "drill", "historical = 역사와 관련된 · 오답률 59%",
            "The foundation published a detailed report on the _______ significance of the restored bridge.",
            ["historic", "historical", "historian", "historically"], 1,
            "명사 significance 앞 '역사와 관련된' → historical. '역사적으로 중요한'은 historic.",
            "복원된 다리의 '역사적' 의의에 관한 보고서라는 뜻으로, '역사와 관련된, 역사 연구의'라는 뜻의 historical(B)이 알맞습니다. historic은 '역사적으로 중요한'이라는 뜻이고, historian은 '역사학자', historically는 부사입니다. 따라서 historical(B)이 정답입니다.",
        ),
        _q(
            "d7q8", "drill", "사물이 주는 감정 · 오답률 63%",
            "The workshop on negotiation skills was so _______ that the company plans to offer it again next quarter.",
            ["interest", "interesting", "interested", "interestingly"], 1,
            "워크숍이 '흥미로운' → interesting(-ing).",
            "워크숍(workshop)이 참가자들에게 흥미를 주는 대상이므로 현재분사 interesting(B)이 정답입니다. interested는 사람이 '흥미를 느끼는' 상태를 나타내고, interest는 명사·동사, interestingly는 부사입니다. 따라서 interesting(B)이 정답입니다.",
        ),
        _q(
            "d7q9", "drill", "be satisfied with · 오답률 64%",
            "The client was not fully _______ with the first draft and asked for several major revisions.",
            ["satisfy", "satisfying", "satisfied", "satisfactory"], 2,
            "사람 주어 + be satisfied with = 만족한.",
            "주어 The client(사람)가 초안에 '만족한' 상태인지를 묻는 문맥이므로 satisfied(C)가 정답입니다. be satisfied with(~에 만족하다)로 굳어진 표현입니다. satisfying은 '만족스러운' 대상, satisfactory는 '만족스러운·충분한', satisfy는 동사입니다. 따라서 satisfied(C)가 정답입니다.",
        ),
        _q(
            "d7q10", "drill", "분사구문 수동 · 오답률 62%",
            "_______ in the heart of the financial district, the consulting firm attracts clients from all over the country.",
            ["Locate", "Located", "Locating", "To locate"], 1,
            "회사가 '위치해진' → 과거분사 Located.",
            "분사구문의 주어 the consulting firm이 금융가 중심에 '위치해 있는' 수동 관계이므로 Located(B)가 정답입니다. be located in(~에 위치하다) 표현을 분사구문으로 줄인 형태입니다. Locating은 능동의 현재분사, Locate는 동사 원형, To locate는 부정사입니다. 따라서 Located(B)가 정답입니다.",
        ),
        _q(
            "d7q11", "drill", "타동사 raise · 오답률 63%",
            "The city council voted to _______ the bus fare by 200 won starting next month.",
            ["raise", "rise", "arise", "arouse"], 0,
            "목적어 the bus fare → '~을 인상하다' raise.",
            "요금(fare)을 인상한다는 뜻으로 뒤에 목적어 the bus fare가 있으므로 타동사 raise(A)가 정답입니다. rise는 자동사, arise는 '발생하다', arouse는 '불러일으키다'라는 뜻입니다. 금리를 올리면 raise, 가격이 오르면 rise로 기억하세요. 따라서 raise(A)가 정답입니다.",
        ),
        _q(
            "d7q12", "drill", "자동사 lie · 오답률 66%",
            "The invoices are _______ on the manager's desk, waiting to be stamped and mailed.",
            ["laying", "lying", "laid", "lain"], 1,
            "송장이 스스로 '놓여 있는' → lying. '~을 놓았다'는 laid.",
            "송장들이 책상 위에 '놓여 있는' 상태를 나타내므로 자동사 lie의 현재분사 lying(B)이 정답입니다. laying은 타동사 lay의 현재분사로 '~을 놓는 중인', laid는 '~을 놓았다'는 과거분사, lain은 lie의 과거분사입니다. 따라서 lying(B)이 정답입니다.",
        ),
        _q(
            "d7q13", "drill", "remind A of B · 오답률 62%",
            "Could you _______ the new interns of the parking permit procedure when they arrive?",
            ["remember", "remind", "recall", "memorize"], 1,
            "사람 목적어 + of → remind.",
            "사람 목적어 the new interns와 전치사 of가 함께 있는 구조이므로 '~에게 상기시키다'라는 remind(B)가 정답입니다. remember는 '기억하다', recall은 '회상하다', memorize는 '암기하다'라는 뜻입니다. 따라서 remind(B)가 정답입니다.",
        ),
        _q(
            "d7q14", "drill", "hardly = 거의 ~않다 · 오답률 65%",
            "The sales team has _______ any time to prepare the annual report because of the sudden audit.",
            ["hard", "hardly", "almost", "nearly"], 1,
            "'시간이 거의 없다' → hardly any. hard는 '열심히'.",
            "갑작스러운 감사 때문에 연간 보고서를 준비할 '시간이 거의 없다'라는 문맥이므로 '거의 ~않다'라는 뜻의 hardly(B)가 any time과 함께 쓰여 정답입니다. hard는 '열심히·세게', almost와 nearly는 '거의'라는 긍정의 뜻이라 '거의 시간이 있다'가 되어 문맥과 어긋납니다. 따라서 hardly(B)가 정답입니다.",
        ),
        _q(
            "d7q15", "drill", "late = 늦게 · 오답률 58%",
            "Ms. Park apologized for arriving _______ to the client meeting because of heavy traffic.",
            ["late", "lately", "later", "latest"], 0,
            "arrive late = 늦게 도착하다. lately는 '최근에'.",
            "약속 시간보다 '늦게' 도착했다는 뜻이므로 late(A)가 정답입니다. lately는 '최근에', later는 '나중에', latest는 '가장 최근의·최신의'입니다. arrive late(늦게 도착하다)로 기억하세요. 따라서 late(A)가 정답입니다.",
        ),
        _q(
            "d7q16", "drill", "highly = 매우·높이 · 오답률 61%",
            "The consultant is _______ regarded for her expertise in cross-border taxation.",
            ["high", "highly", "higher", "highest"], 1,
            "regarded 앞 '매우·높이' → highly. 물리적 높이는 high.",
            "과거분사 regarded를 꾸미며 '매우, 높이'라는 추상적 뜻이 필요한 자리이므로 highly(B)가 정답입니다. high는 물리적 '높이'를 뜻하는 부사, higher와 highest는 비교급·최상급입니다. be highly regarded(높이 평가받다)로 기억하세요. 따라서 highly(B)가 정답입니다.",
        ),
        _q(
            "d7q17", "drill", "principal = 주된 · 오답률 60%",
            "The _______ reason for opening the new branch was to serve customers in the northern region.",
            ["principal", "principle", "principally", "principled"], 0,
            "명사 reason 앞 '주된' → principal(a). '원칙'은 principle(e).",
            "명사 reason 앞에서 '주된, 주요한'이라는 뜻을 전하는 형용사 자리이므로 principal(A)이 정답입니다. principle은 '원칙'이라는 명사, principally는 부사, principled는 '원칙을 지키는'이라는 뜻입니다. 따라서 principal(A)이 정답입니다.",
        ),
        _q(
            "d7q18", "drill", "considerate = 사려 깊은 · 오답률 62%",
            "The hotel staff were very _______ toward guests who needed extra assistance during the renovation.",
            ["considerate", "considerable", "considering", "considered"], 0,
            "사람 + toward → considerate. considerable은 '상당한'.",
            "호텔 직원들이 도움이 필요한 투숙객을 향해 '사려 깊은' 태도를 보였다는 문맥이므로 considerate(A)가 정답입니다. considerable은 '상당한'이라는 뜻으로 양·정도를 나타내고, considering은 '~을 고려하면'이라는 전치사, considered는 '고려된'입니다. 따라서 considerate(A)가 정답입니다.",
        ),
        _q(
            "d7q19", "drill", "affect = ~에 영향을 주다 · 오답률 59%",
            "The new tax law will directly _______ the profits of small manufacturing businesses.",
            ["affect", "effect", "affective", "effectively"], 0,
            "조동사 will 뒤 동사 원형 + 목적어 → affect. 명사는 effect.",
            "조동사 will과 부사 directly 뒤에 동사 원형이 오고 목적어 the profits를 바로 받으므로 '~에 영향을 주다'라는 타동사 affect(A)가 정답입니다. effect는 명사 '결과·영향', affective는 '감정의', effectively는 부사입니다. 따라서 affect(A)가 정답입니다.",
        ),
        _q(
            "d7q20", "drill", "quit = 중단하다 · 오답률 60%",
            "The supplier decided to _______ delivering to that region after repeated payment delays.",
            ["quiet", "quite", "quit", "quietly"], 2,
            "to 뒤 동사 원형 '중단하다' → quit. quit + 동명사(delivering).",
            "to 뒤에 동사 원형이 오고 반복된 대금 지연 이후 그 지역으로의 '배송을 중단하다'라는 뜻이므로 quit(C)가 정답입니다. quit + 동명사 형태로 '~하는 것을 그만두다'로 쓰입니다. quite는 '꽤'라는 부사, quiet는 '조용한' 형용사, quietly는 '조용히'라는 부사입니다. 따라서 quit(C)가 정답입니다.",
        ),
    ]
    return {
        "topic": "주간 누적 모의고사",
        "title": "1주차 누적 모의고사 (20문항)",
        "summary": "Day 1–6에서 배운 철자·품사·닮은꼴 어휘·분사·혼동 동사·부사 함정을 20문항 누적 모의고사로 총점검합니다.",
        "assignment_prompt": "1주차 모의고사에서 틀린 문항 중 하나를 골라, 어떤 함정 유형이었는지와 3초컷 기준을 한 줄로 적어 보세요.",
        "note_title": "Day 7 총복습 노트 · 1주차 누적 모의고사 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 8 · 양보 전치사 vs 접속사 (despite / in spite of / although / even though)
# ---------------------------------------------------------------------------

def day8():
    note = """# Day 8 · despite vs although 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. despite (전치사 + 명사구) vs although (접속사 + 절)
   - despite the heavy rain / although it rained heavily
   - 3초컷: 뒤에 명사·-ing → despite, 뒤에 S+V → although

2. in spite of (전치사 + 명사구) vs even though (접속사 + 절)
   - in spite of his lack of experience / even though he lacks experience
   - 3초컷: of가 붙으면 명사구(in spite of = despite), though가 붙으면 절(even though = although 강조)

3. because of (전치사 + 명사구) vs because (접속사 + 절)
   - because of the delay / because the flight was delayed
   - 3초컷: of가 붙으면 명사구, 떨어지면 절

4. despite + 명사 vs despite the fact that + 절
   - despite a decline in sales / despite the fact that sales fell
   - 3초컷: despite 뒤에 S+V가 오려면 the fact that을 끼워 넣는다

5. however (부사: However, S+V) vs although (접속사)
   - However, the cost was high. (O) / Although the cost was high. (O)
   - 3초컷: however는 접속사가 아닌 문장 부사 — 두 문장을 however 하나로 이으면 틀린다

## 셀프 체크
- "비가 많이 와도" → despite the heavy rain / although it rained heavily
- "경험이 없음에도" → in spite of his lack of experience
- "지연 때문에" → because of the delay / because the flight was delayed
- "매출이 줄었음에도" → despite the fact that sales fell
- "그러나" → However, (세미콜론·마침표 뒤 부사)
"""
    quiz = [
        _q(
            "d8q1", "warmup", "전치사 + 명사구 · 오답률 73%",
            "_______ the high cost of raw materials, the company managed to keep its product prices unchanged.",
            ["Although", "Despite", "Even though", "Because"], 1,
            "빈칸 뒤 the high cost(명사구) → 전치사 Despite.",
            "빈칸 뒤에 주어+동사가 아닌 명사구 the high cost of raw materials가 오므로 전치사 Despite(B)가 정답입니다. Although와 Even though는 접속사라 뒤에 절(S+V)이 와야 하고, Because도 접속사입니다. 'Despite + 명사구'로 기억하세요. 따라서 Despite(B)가 정답입니다.",
        ),
        _q(
            "d8q2", "warmup", "접속사 + 절 · 오답률 70%",
            "_______ the product received poor reviews in its first week, sales increased steadily afterward.",
            ["Despite", "In spite of", "Although", "Due to"], 2,
            "빈칸 뒤 the product received(절) → 접속사 Although.",
            "빈칸 뒤에 the product received poor reviews라는 완전한 절(주어+동사)이 오므로 접속사 Although(C)가 정답입니다. Despite와 In spite of는 전치사라 명사구를 이끌고, Due to도 전치사입니다. 'Although + S + V' 구조를 확인하세요. 따라서 Although(C)가 정답입니다.",
        ),
        _q(
            "d8q3", "warmup", "전치사 because of + 명사구 · 오답률 66%",
            "The outdoor ceremony was moved indoors _______ the sudden thunderstorm.",
            ["although", "even though", "because of", "because"], 2,
            "뒤에 the sudden thunderstorm(명사구) → because of. because는 절.",
            "빈칸 뒤에 명사구 the sudden thunderstorm이 오므로 '~ 때문에'라는 전치사 because of(C)가 정답입니다. although와 even though는 양보의 접속사, because는 원인의 접속사라 뒤에 절(S+V)이 필요합니다. of가 붙으면 명사구, 떨어지면 절로 기억하세요. 따라서 because of(C)가 정답입니다.",
        ),
        _q(
            "d8q4", "drill", "접속사 even though + 절 · 오답률 64%",
            "_______ she had submitted her application on time, Ms. Han was not invited to the interview.",
            ["Even though", "In spite of", "Despite", "Because of"], 0,
            "뒤에 she had submitted(절) + 양보 문맥 → Even though.",
            "빈칸 뒤에 she had submitted her application on time이라는 절이 오고, 지원서를 제때 냈음에도 면접에 초대되지 않았다는 양보 문맥이므로 접속사 Even though(A)가 정답입니다. In spite of와 Despite는 전치사라 명사구를 이끌고, Because of도 전치사입니다. 따라서 Even though(A)가 정답입니다.",
        ),
        _q(
            "d8q5", "drill", "전치사 due to + 명사구 · 오답률 61%",
            "The manufacturer had to recall the batch _______ a defect in the battery casing.",
            ["because", "due to", "although", "even though"], 1,
            "뒤에 a defect(명사구) → 전치사 due to.",
            "빈칸 뒤에 명사구 a defect in the battery casing이 오므로 '~ 때문에'라는 전치사 due to(B)가 정답입니다. because, although, even though는 모두 접속사라 뒤에 절(S+V)이 와야 합니다. due to + 명사구로 기억하세요. 따라서 due to(B)가 정답입니다.",
        ),
        _q(
            "d8q6", "drill", "despite + 명사 (the fact) · 오답률 62%",
            "_______ the fact that the rent was higher than expected, the young designer chose the studio near the station.",
            ["Despite", "Although", "Even though", "While"], 0,
            "despite the fact that = ~에도 불구하고. despite 뒤에 명사 the fact가 왔으니 despite.",
            "빈칸 뒤에 the fact that ...라는 명사구가 오고 양보의 의미이므로 전치사 Despite(A)가 정답입니다. Although, Even though, While은 접속사라 뒤에 바로 절이 와야 하며, the fact가 있으면 despite the fact that의 명사구 구조가 됩니다. 따라서 Despite(A)가 정답입니다.",
        ),
        _q(
            "d8q7", "drill", "Although + 절 · 오답률 63%",
            "_______ sales rose by 12 percent last quarter, the company's overall profit remained flat.",
            ["Despite", "In spite of", "Although", "Due to"], 2,
            "뒤에 sales rose(절) + 대조 → Although.",
            "빈칸 뒤에 sales rose by 12 percent라는 절이 오고 매출 상승에도 이익이 정체했다는 대조 문맥이므로 접속사 Although(C)가 정답입니다. Despite와 In spite of, Due to는 전치사라 명사구가 필요합니다. 따라서 Although(C)가 정답입니다.",
        ),
        _q(
            "d8q8", "drill", "In spite of + 명사구 · 오답률 60%",
            "_______ the bad weather, the outdoor team-building event went ahead as planned.",
            ["Although", "In spite of", "Even though", "Because"], 1,
            "뒤에 the bad weather(명사구) → In spite of.",
            "빈칸 뒤에 명사구 the bad weather가 오므로 전치사 In spite of(B)가 정답입니다. Although와 Even though는 접속사라 뒤에 절이 와야 하고, Because도 접속사입니다. In spite of는 Despite와 같은 뜻으로 명사구를 이끕니다. 따라서 In spite of(B)가 정답입니다.",
        ),
        _q(
            "d8q9", "drill", "because of + 명사구 · 오답률 59%",
            "The shipment was delayed _______ a mechanical problem at the distribution center.",
            ["although", "because", "because of", "even though"], 2,
            "뒤에 a mechanical problem(명사구) → because of.",
            "빈칸 뒤에 명사구 a mechanical problem at the distribution center가 오므로 전치사 because of(C)가 정답입니다. although, because, even though는 모두 접속사라서 뒤에 주어+동사가 와야 합니다. 따라서 because of(C)가 정답입니다.",
        ),
        _q(
            "d8q10", "drill", "however는 접속사가 아닌 부사 · 오답률 65%",
            "The initial design was approved; _______, the construction company requested several changes before starting work.",
            ["although", "however", "despite", "even though"], 1,
            "세미콜론 뒤 '그러나' → However. although/despite는 절·명사구를 이끄는 접속사·전치사.",
            "세미콜론 뒤에서 '그러나'라는 말을 이어 주는 문장 부사 however(B)가 정답입니다. however는 접속사가 아니라 부사이므로 두 절을 그 자체로 이을 수 없습니다. although와 even though는 접속사, despite는 전치사이므로 세미콜론 뒤에 단독으로 쓰일 수 없습니다. 따라서 however(B)가 정답입니다.",
        ),
    ]
    return {
        "topic": "전치사 vs 접속사",
        "title": "despite vs although: 명사구냐 절이냐",
        "summary": "despite·in spite of는 명사구 뒤, although·even though는 주어+동사 절 뒤 — 빈칸 뒤의 형태만 보고 1초 만에 갈라내는 양보 표현 5쌍을 정리합니다.",
        "assignment_prompt": "빈칸 뒤가 명사구인지 절인지로 갈리는 전치사·접속사 짝 1개를 골라 한 줄로 정리해 보세요.",
        "note_title": "Day 8 짝꿍 노트 · despite vs although 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 9 · 시간·기간 전치사 vs 접속사 (during/while, by/until, within/in, throughout/through)
# ---------------------------------------------------------------------------

def day9():
    note = """# Day 9 · during vs while 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. during (전치사 + 명사: ~ 동안) vs while (접속사 + 절: ~하는 동안)
   - during the meeting / while we were meeting
   - 3초컷: 뒤에 명사 → during, 뒤에 S+V → while

2. for (기간의 '길이' + 숫자) vs during (특정 기간 '안에' 일어난 일)
   - for three weeks / during the three-week period
   - 3초컷: 숫자·기간의 길이 앞에는 for, 특정 시기·행사 앞에는 during

3. by (~까지 완료: 마감 시점) vs until (~까지 계속: 지속 시점)
   - submit by Friday (금요일까지 제출) / stay until Friday (금요일까지 머문다)
   - 3초컷: 그때까지 '끝내야' 하면 by, 그때까지 '계속'하면 until

4. within (~이내에: 기간 한도) vs in (~후에: 지금부터 그 시간이 지나면)
   - within 24 hours (24시간 이내) / in two weeks (2주 후)
   - 3초컷: 빠듯한 기한·한도는 within, 미래 시점 '~후'는 in

5. throughout (전 기간 내내) vs through (~을 통해·가로질러 / 기간 내내)
   - throughout the year / through the tunnel / Monday through Friday
   - 3초컷: '내내' 강조는 throughout, '~을 통해·거쳐'는 through

## 셀프 체크
- "회의 중에" → during the meeting / "우리가 회의하는 동안" → while we were meeting
- "3주 동안" → for three weeks
- "금요일까지 제출" → submit by Friday / "금요일까지 머물다" → stay until Friday
- "24시간 이내에" → within 24 hours / "2주 후에" → in two weeks
- "일 년 내내" → throughout the year / "도시를 가로질러" → through the city
"""
    quiz = [
        _q(
            "d9q1", "warmup", "during + 명사 · 오답률 70%",
            "The fire alarm went off _______ the quarterly safety briefing, causing everyone to evacuate quickly.",
            ["while", "during", "when", "as"], 1,
            "뒤에 the briefing(명사) → during. while은 절.",
            "빈칸 뒤에 명사구 the quarterly safety briefing이 오므로 전치사 during(B)가 정답입니다. while, when, as는 접속사라 뒤에 주어+동사 절이 와야 합니다. 'during + 명사'로 기억하세요. 따라서 during(B)가 정답입니다.",
        ),
        _q(
            "d9q2", "warmup", "while + 절 · 오답률 67%",
            "_______ the supervisors were reviewing the inventory, the warehouse staff reorganized the shelves.",
            ["During", "While", "For", "Within"], 1,
            "뒤에 the supervisors were reviewing(절) → While.",
            "빈칸 뒤에 the supervisors were reviewing the inventory라는 절(주어+동사)이 오므로 접속사 While(B)이 정답입니다. During, For, Within은 전치사라 명사구가 필요합니다. 'While + S + V' 구조를 확인하세요. 따라서 While(B)가 정답입니다.",
        ),
        _q(
            "d9q3", "warmup", "for + 기간의 길이 · 오답률 63%",
            "The new employees will attend an intensive training program _______ six weeks before joining their teams.",
            ["during", "for", "within", "while"], 1,
            "six weeks(기간의 길이) → for.",
            "숫자로 기간의 '길이'를 나타내는 six weeks 앞에는 전치사 for(B)가 와야 합니다. during은 특정 기간·행사 '동안'을 나타내며 보통 the training period처럼 시기를 가리키는 명사와 쓰이고, within은 '~이내에', while은 접속사입니다. 따라서 for(B)가 정답입니다.",
        ),
        _q(
            "d9q4", "drill", "by = 마감 시점 · 오답률 68%",
            "All expense reports must be submitted _______ Friday afternoon so that the finance team can process them.",
            ["until", "by", "during", "since"], 1,
            "'그때까지 제출을 끝내야' → by. '그때까지 계속'은 until.",
            "금요일 오후까지 보고서를 '제출해야 한다'는 마감 시점의 의미이므로 by(B)가 정답입니다. until은 '~까지 계속하다'라는 지속의 의미라 submit until Friday가 되면 '금요일까지 계속 제출한다'가 되어 어색합니다. during은 '~동안', since는 '~이후로'입니다. 따라서 by(B)가 정답입니다.",
        ),
        _q(
            "d9q5", "drill", "until = 지속 · 오답률 64%",
            "The repair shop will remain closed _______ the end of next week due to the annual maintenance.",
            ["by", "until", "within", "in"], 1,
            "remain closed(계속 닫혀 있음) + until.",
            "수리점이 다음 주 말까지 '계속' 문을 닫는다는 지속의 의미이므로 until(B)이 정답입니다. by는 '그때까지 끝내야 한다'는 완료의 마감 시점을 나타내므로 remain closed와 어색합니다. within은 '~이내에', in은 '~후에'입니다. 따라서 until(B)이 정답입니다.",
        ),
        _q(
            "d9q6", "drill", "within = ~이내에 · 오답률 62%",
            "Applicants who submit their documents _______ ten business days will be given priority in the review process.",
            ["within", "in", "after", "until"], 0,
            "10일 '이내에' 제출 → within. '10일 후'는 in.",
            "서류를 열 영업일 '이내에' 제출한 지원자에게 우선권을 준다는 뜻이므로 within(A)이 정답입니다. in ten business days는 '열 영업일 후에'라는 뜻이라 기한의 의미와 어긋나고, after는 '~후에', until은 '~까지 계속'입니다. 따라서 within(A)이 정답입니다.",
        ),
        _q(
            "d9q7", "drill", "in + 기간 = ~후에 · 오답률 60%",
            "The construction of the new plant is expected to be completed _______ two years.",
            ["within", "in", "by", "during"], 1,
            "미래 시점 '2년 후에 완공' → in two years.",
            "시제가 is expected to be completed로 미래 시점을 나타내며 '2년 후에' 완공될 것으로 예상된다는 뜻이므로 in(B)이 정답입니다. within two years는 '2년 이내에'라는 기한의 의미, by two years는 어색한 표현, during은 '~동안'입니다. 따라서 in(B)이 정답입니다.",
        ),
        _q(
            "d9q8", "drill", "throughout = 내내 · 오답률 61%",
            "Smoking is prohibited _______ the building, including every stairwell and restroom.",
            ["throughout", "through", "within", "during"], 0,
            "건물 '전체'에서 금연 → throughout. '~을 가로질러'는 through, '~이내'는 within.",
            "건물 '구석구석 전체'에서 흡연이 금지된다는 뜻이므로 throughout(A)가 정답입니다. through는 '~을 가로질러·통과하여', within은 '~이내에', during은 시간 '~동안'이라는 뜻입니다. 장소 명사 앞에서 '전 지역·전체'를 강조할 때는 throughout를 씁니다. 따라서 throughout(A)가 정답입니다.",
        ),
        _q(
            "d9q9", "drill", "through = ~을 통과하여 · 오답률 58%",
            "The new highway will run _______ the center of the city, connecting the airport and the harbor.",
            ["throughout", "through", "during", "within"], 1,
            "도시 중심을 '가로질러' → through. '내내'는 throughout.",
            "고속도로가 도시 중심을 '가로질러' 지난다는 공간 통과의 의미이므로 through(B)가 정답입니다. throughout는 '전 기간·전 지역 내내'라는 뜻으로 공간을 가로질러 통과하는 이미지와 다르고, during은 '~동안', within은 '~이내에'입니다. 따라서 through(B)가 정답입니다.",
        ),
        _q(
            "d9q10", "drill", "during + 특정 시기 · 오답률 59%",
            "The audit committee met twice _______ the second quarter to review the compliance reports.",
            ["for", "during", "while", "until"], 1,
            "the second quarter(특정 시기) 동안 → during.",
            "특정 시기인 the second quarter '동안' 두 번 회의를 열었다는 뜻이므로 during(B)이 정답입니다. for는 기간의 길이(예: for three months)를 나타낼 때 쓰이고, while은 접속사, until은 '~까지'입니다. the second quarter처럼 특정 시기 명사 앞에는 during을 씁니다. 따라서 during(B)이 정답입니다.",
        ),
    ]
    return {
        "topic": "시간 전치사·접속사",
        "title": "during vs while · by vs until: 시간 함정 5쌍",
        "summary": "during vs while, for vs during, by vs until, within vs in, throughout vs through — 시간을 나타내는 전치사·접속사의 결이 갈리는 5쌍을 문맥으로 구별합니다.",
        "assignment_prompt": "by와 until처럼 헷갈렸던 시간 표현 1쌍을 골라 완료/지속 기준으로 한 줄 설명해 보세요.",
        "note_title": "Day 9 짝꿍 노트 · during vs while 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 10 · 상관접속사 & 수일치·병치
# ---------------------------------------------------------------------------

def day10():
    note = """# Day 10 · 상관접속사 & 병치 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. not only A but also B (동사는 가까운 B에 수일치 + 양쪽 병치)
   - Not only the manager but also the employees are attending. / not only to reduce costs but also to improve quality
   - 3초컷: 동사는 B에 맞추고, not only 뒤와 but also 뒤의 형태를 맞춘다

2. either A or B (동사는 가까운 B에 수일치)
   - Either the CEO or the directors are attending.
   - 3초컷: either A or B → 동사는 B에 맞춘다

3. neither A nor B (동사는 가까운 B에 수일치)
   - Neither the printer nor the computers are working.
   - 3초컷: neither A nor B → 동사는 B에 맞춘다

4. both A and B (항상 복수 동사)
   - Both the manager and the staff are working overtime.
   - 3초컷: both A and B는 두 개를 합쳐 항상 복수 취급

5. A as well as B / A along with B / A together with B (동사는 A에 수일치, B는 부가구)
   - The manager, as well as the employees, is attending.
   - 3초컷: as well as·along with·together with 앞의 A에 수일치 (쉼표 사이 부가구)

## 병치 3초컷 공식
- not only A but also B / both A and B / between A and B → A와 B는 같은 품사·형태
- 명사 and 명사, 형용사 and 형용사, to부정사 and (to)부정사, 동명사 and 동명사

## 셀프 체크
- "관리자뿐 아니라 직원들도" → Not only the manager but also the employees are ...
- "CEO이거나 임원들이" → Either the CEO or the directors are ...
- "프린터도 컴퓨터도" → Neither the printer nor the computers are ...
- "마케팅팀과 디자인팀 둘 다" → Both the marketing team and the design team are ...
- "팀장, 팀원들과 함께" → The project leader, as well as the team members, is ...
"""
    quiz = [
        _q(
            "d10q1", "warmup", "not only A but also B 수일치 · 오답률 72%",
            "Not only the sales director but also the regional managers _______ scheduled to attend the conference call.",
            ["is", "are", "was", "has been"], 1,
            "동사는 가까운 B(regional managers)에 맞춰 복수 are.",
            "not only A but also B 구조에서는 동사가 가까운 B에 수일치하므로, B인 the regional managers(복수)에 맞춰 are(B)가 정답입니다. is, was, has been은 단수 동사라 managers와 맞지 않습니다. 따라서 are(B)가 정답입니다.",
        ),
        _q(
            "d10q2", "warmup", "either A or B 수일치 · 오답률 68%",
            "Either the branch manager or the assistant managers _______ responsible for closing the store every night.",
            ["is", "are", "was", "has"], 1,
            "either A or B → 동사는 가까운 B(assistant managers)에 맞춰 are.",
            "either A or B 구조에서는 동사가 B에 수일치하므로 복수 명사 the assistant managers에 맞춰 are(B)가 정답입니다. is, was, has는 단수 동사입니다. 따라서 are(B)가 정답입니다.",
        ),
        _q(
            "d10q3", "warmup", "neither A nor B 수일치 · 오답률 65%",
            "Neither the receptionist nor the secretaries _______ aware of the schedule change until this morning.",
            ["was", "were", "has been", "is"], 1,
            "neither A nor B → 동사는 가까운 B(the secretaries)에 맞춰 were.",
            "neither A nor B 구조에서는 동사가 가까운 B에 수일치하므로 복수 명사 the secretaries에 맞춰 were(B)가 정답입니다. was, has been, is는 단수 동사입니다. 따라서 were(B)가 정답입니다.",
        ),
        _q(
            "d10q4", "drill", "both A and B 항상 복수 · 오답률 63%",
            "Both the marketing team and the design team _______ working overtime to launch the new campaign on time.",
            ["is", "are", "was", "has been"], 1,
            "both A and B → 항상 복수 동사 are.",
            "both A and B 구조는 A와 B를 함께 보아 항상 복수 취급하므로 are(B)가 정답입니다. is, was, has been은 단수 동사입니다. 따라서 are(B)가 정답입니다.",
        ),
        _q(
            "d10q5", "drill", "as well as는 A에 수일치 · 오답률 70%",
            "The project leader, as well as the team members, _______ required to submit a weekly progress report.",
            ["is", "are", "have", "were"], 0,
            "A, as well as B, → 동사는 A(the project leader)에 맞춰 단수 is.",
            "A, as well as B, 구조에서 as well as 이하는 부가적 표현이므로 동사는 앞의 A인 The project leader(단수)에 수일치해야 합니다. 따라서 is(A)가 정답입니다. are, have, were는 복수 동사라서 단수 주어와 맞지 않습니다. 따라서 is(A)가 정답입니다.",
        ),
        _q(
            "d10q6", "drill", "nor B에 수일치 · 오답률 64%",
            "Neither the updated software nor the new printer _______ functioning properly after the power outage.",
            ["were", "are", "was", "have been"], 2,
            "neither A nor B → 가까운 B(the new printer, 단수)에 맞춰 was.",
            "neither A nor B 구조에서는 동사가 가까운 B에 수일치하므로 단수 명사 the new printer에 맞춰 was(C)가 정답입니다. were, are, have been은 복수 동사입니다. 따라서 was(C)가 정답입니다.",
        ),
        _q(
            "d10q7", "drill", "not only A but also B 병치 · 오답률 62%",
            "The new policy requires employees to not only wear identification badges but also _______ visitor passes at the front desk.",
            ["to sign in for", "sign in for", "signing in for", "signed in for"], 1,
            "not only wear ... but also ___ → 동사원형 sign in for 병치.",
            "not only A but also B 구조에서는 A와 B가 같은 형태로 병치되어야 합니다. A가 wear(동사 원형)이므로 B 자리에도 동사 원형 sign in for(B)가 와야 합니다. to sign in for는 부정사, signing은 동명사·현재분사, signed는 과거형·과거분사입니다. 따라서 sign in for(B)가 정답입니다.",
        ),
        _q(
            "d10q8", "drill", "both A and B 병치(형용사) · 오답률 60%",
            "The training program is designed to develop both technical knowledge and _______ leadership skills.",
            ["practical", "practically", "practice", "practicing"], 0,
            "both technical knowledge and ___ leadership skills → 형용사 병치.",
            "both A and B에서 A가 technical knowledge(형용사+명사)이므로 B 자리에도 형용사 practical이 명사 leadership skills를 꾸미는 병치 구조가 되어야 합니다. practically는 부사, practice는 명사·동사, practicing은 동명사·현재분사입니다. 따라서 practical(A)가 정답입니다.",
        ),
        _q(
            "d10q9", "drill", "together with는 A에 수일치 · 오답률 61%",
            "The CEO, together with the department heads, _______ the yearly budget plan next Monday.",
            ["are reviewing", "reviews", "review", "have reviewed"], 1,
            "A, together with B → 동사는 A(The CEO, 단수)에 맞춰 reviews.",
            "A, together with B, 구조에서 together with 이하는 부가구이므로 동사는 앞의 주어 The CEO(단수)에 수일치해야 합니다. 따라서 단수 동사 reviews(B)가 정답입니다. are reviewing, review, have reviewed는 복수 동사입니다. 따라서 reviews(B)가 정답입니다.",
        ),
        _q(
            "d10q10", "drill", "nor B(복수)에 수일치 · 오답률 66%",
            "Neither the manager nor the employees _______ willing to work on the holiday without additional pay.",
            ["is", "was", "are", "has been"], 2,
            "neither A nor B → 가까운 B(the employees, 복수)에 맞춰 are.",
            "neither A nor B 구조에서는 동사가 가까운 B에 수일치하므로 복수 명사 the employees에 맞춰 are(C)가 정답입니다. is, was, has been은 단수 동사입니다. 따라서 are(C)가 정답입니다.",
        ),
    ]
    return {
        "topic": "상관접속사·병치",
        "title": "상관접속사 & 병치 3초컷",
        "summary": "not only A but also B, either A or B, neither A nor B, both A and B, A as well as B — 수일치의 기준과 병치 구조를 상관접속사 5쌍으로 정리합니다.",
        "assignment_prompt": "상관접속사 중 동사 수일치가 헷갈렸던 짝 1개와 기준을 한 줄로 적어 보세요.",
        "note_title": "Day 10 짝꿍 노트 · 상관접속사 & 병치 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 11 · 관계사 (which vs what vs that, who/whom/whose, where/when/why)
# ---------------------------------------------------------------------------

def day11():
    note = """# Day 11 · 관계사 함정 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. which / that (선행사 있는 관계대명사 + 불완전 문장) vs what (선행사 없음 = the thing that)
   - The report which was submitted ... / What the client wants is ...
   - 3초컷: 빈칸 앞에 선행사(명사)가 있으면 which/that, 없으면 what

2. which (사물, 불완전) vs that (사물·사람, 불완전; 전치사 뒤·계속적 용법에는 못 씀)
   - the documents that/which arrived / in which (O) in that (X) / The contract, which was signed ... (O)
   - 3초컷: 전치사 뒤에는 which만, 쉼표 뒤 계속적 용법에도 which만

3. who (사람 주격) vs whom (사람 목적격) vs whose (소유격: 뒤에 명사)
   - the candidate who applied / the client whom we met / the client to whom ... / the company whose shares ...
   - 3초컷: 관계사절에 주어가 없으면 who, 목적어가 빠지면 whom, 뒤에 명사가 있으면 whose

4. where (장소 선행사 + 완전한 문장) vs which (불완전 문장)
   - the city where the plant is located (완전) / the city which we visited (불완전)
   - 3초컷: 관계사절이 완전하면 where, 불완전하면 which

5. when (시간 선행사 + 완전한 문장) vs why (reason 선행사 + 완전한 문장)
   - the day when the contract expires / the reason why sales fell
   - 3초컷: 선행사가 시간이면 when, 이유(reason)면 why — 절이 완전해야 함

## 셀프 체크
- "그가 성취한 것" → what he accomplished (선행사 없음)
- "제출된 서류" → the documents which/that were submitted
- "우리가 계약한 컨설턴트" → the consultant with whom we signed
- "이력서가 뽑힌 지원자" → the candidate whose resume was chosen
- "공장이 위치한 도시" → the city where the plant is located
"""
    quiz = [
        _q(
            "d11q1", "warmup", "what = 선행사 없는 관계대명사 · 오답률 75%",
            "The manager was impressed with _______ the new intern had accomplished during orientation week.",
            ["that", "which", "what", "where"], 2,
            "빈칸 앞에 선행사가 없다 → what(= the thing that).",
            "전치사 with 뒤에서 '~한 것'이라는 뜻으로 선행사 없이 명사절을 이끄는 what(C)이 정답입니다. that과 which는 앞에 선행사가 있어야 하는 관계대명사이고, where는 장소를 나타내는 관계부사입니다. accomplished의 목적어가 빠져 있으므로 what이 필요합니다. 따라서 what(C)가 정답입니다.",
        ),
        _q(
            "d11q2", "warmup", "which + 불완전 문장 · 오답률 67%",
            "The documents _______ were submitted after the deadline will not be considered for the scholarship.",
            ["what", "who", "which", "where"], 2,
            "선행사 The documents + 주어가 빠진 절 → which.",
            "선행사 The documents(사물)가 앞에 있고 뒤 절에서 주어가 빠져 있으므로 관계대명사 which(C)가 정답입니다. what은 선행사가 없을 때 사용하고, who는 사람 선행사, where는 장소 선행사 뒤에 완전한 절이 올 때 씁니다. 따라서 which(C)가 정답입니다.",
        ),
        _q(
            "d11q3", "warmup", "what vs which · 오답률 70%",
            "The committee praised _______ the research team had achieved in such a short period.",
            ["that", "what", "which", "whom"], 1,
            "선행사 없음 + '~한 것' → what.",
            "빈칸 앞에 선행사가 없고 '연구팀이 성취한 것'이라는 명사절이 필요하므로 what(B)이 정답입니다. that과 which는 선행사가 있어야 하는 관계대명사이고, whom은 사람 선행사 뒤 목적격 관계대명사입니다. 따라서 what(B)이 정답입니다.",
        ),
        _q(
            "d11q4", "drill", "전치사 뒤 whom · 오답률 72%",
            "The consultant with _______ we signed the contract will visit our headquarters next week.",
            ["who", "which", "whom", "whose"], 2,
            "전치사 with + 사람 → whom. 전치사 뒤에는 who를 못 쓴다.",
            "전치사 with 뒤에서 사람 선행사 The consultant를 받는 목적격 관계대명사가 필요하므로 whom(C)이 정답입니다. 전치사 뒤에는 who를 쓸 수 없고, which는 사물 선행사, whose는 소유격으로 뒤에 명사가 와야 합니다. 따라서 whom(C)이 정답입니다.",
        ),
        _q(
            "d11q5", "drill", "where + 완전한 절 · 오답률 68%",
            "The city _______ the company plans to build its new logistics center has offered significant tax benefits.",
            ["which", "where", "that", "what"], 1,
            "선행사 The city(장소) + 완전한 절 → where.",
            "선행사 The city가 장소이고 뒤 절 The company plans to build its new logistics center가 이미 완전하므로 관계부사 where(B)가 정답입니다. which와 that은 뒤 절에 주어나 목적어가 빠진 불완전한 구조일 때 쓰이고, what은 선행사가 없을 때 씁니다. 따라서 where(B)가 정답입니다.",
        ),
        _q(
            "d11q6", "drill", "whose + 명사 · 오답률 65%",
            "The candidate _______ resume was chosen for the final interview had recently graduated from a top university.",
            ["who", "whom", "whose", "which"], 2,
            "빈칸 뒤 명사(resume) → 소유격 whose.",
            "빈칸 뒤에 명사 resume이 오고 '지원자의 이력서'라는 소유 관계를 나타내야 하므로 소유격 관계대명사 whose(C)가 정답입니다. who는 주격, whom은 목적격, which는 사물 선행사용입니다. 따라서 whose(C)가 정답입니다.",
        ),
        _q(
            "d11q7", "drill", "the reason why + 완전한 절 · 오답률 63%",
            "The reason _______ the shipment was postponed was the severe shortage of drivers.",
            ["which", "why", "when", "what"], 1,
            "선행사 the reason + 완전한 절 → why.",
            "선행사 The reason이 '이유'를 나타내고 뒤 절이 완전하므로 관계부사 why(B)가 정답입니다. which는 뒤 절에 주어·목적어가 빠져 있을 때 쓰이고, when은 시간 선행사, what은 선행사가 없을 때 씁니다. 따라서 why(B)가 정답입니다.",
        ),
        _q(
            "d11q8", "drill", "불완전 절 → which · 오답률 64%",
            "The branch office _______ the auditors visited last month is located in Busan.",
            ["where", "which", "when", "what"], 1,
            "visited의 목적어가 빠짐(불완전) → which. where는 완전한 절.",
            "선행사 The branch office(장소)이지만 뒤 절에서 타동사 visited의 목적어가 빠져 불완전하므로 목적격 관계대명사 which(B)가 정답입니다. where는 관계사절이 완전할 때 쓰이고, when은 시간 선행사, what은 선행사가 없을 때 씁니다. 따라서 which(B)가 정답입니다.",
        ),
        _q(
            "d11q9", "drill", "선행사 The day(시간) + 완전한 절 → when · 오답률 60%",
            "The day _______ the merger was officially announced was a turning point for the company.",
            ["which", "when", "where", "why"], 1,
            "시간 선행사 + 완전한 절 → when.",
            "선행사 The day가 시간을 나타내고 뒤 절이 완전하므로 관계부사 when(B)이 정답입니다. which는 불완전한 절, where는 장소 선행사, why는 이유 선행사 the reason 뒤에 씁니다. 따라서 when(B)이 정답입니다.",
        ),
        _q(
            "d11q10", "drill", "what = the thing that · 오답률 62%",
            "That's exactly _______ I meant when I said the proposal needed more financial detail.",
            ["that", "which", "what", "where"], 2,
            "meant의 목적어 + 선행사 없음 → what.",
            "타동사 meant의 목적어가 빠져 있고 앞에 선행사가 없으므로 '~한 것'이라는 뜻의 관계대명사 what(C)이 정답입니다. that과 which는 선행사가 있어야 하고, where는 장소 관계부사입니다. 따라서 what(C)가 정답입니다.",
        ),
    ]
    return {
        "topic": "관계사 함정",
        "title": "관계사 함정: which vs what vs that",
        "summary": "선행사 유무(what vs which/that), 전치사 뒤 관계대명사 whom, 관계부사 where·when·why — 빈칸 앞뒤를 보고 3초 만에 관계사를 고르는 5쌍을 정리합니다.",
        "assignment_prompt": "what과 which/that을 가르는 '선행사 유무' 기준을 오늘 배운 예문과 함께 한 줄로 적어 보세요.",
        "note_title": "Day 11 짝꿍 노트 · 관계사 함정 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 12 · 조건·부사절 접속사 (unless vs in case, if vs whether, provided that, only if)
# ---------------------------------------------------------------------------

def day12():
    note = """# Day 12 · unless vs in case 5쌍 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. unless (~하지 않으면 = if not) vs if (~하면)
   - You will fail unless you submit by Friday. / If you submit by Friday, you will pass.
   - 3초컷: unless 뒤에는 '부정'의 의미가 이미 들어 있다 — unless = if ... not

2. in case (~에 대비해, 혹시 ~할 경우를 대비하여) vs in case of + 명사 (~의 경우에는)
   - Take an umbrella in case it rains. (절) / In case of emergency, call 119. (명사)
   - 3초컷: 뒤에 절(S+V)이면 in case, 뒤에 명사면 in case of

3. if vs whether (전치사 뒤·to부정사 앞·or not과 함께·명사절)
   - whether to accept / It depends on whether he agrees / whether or not
   - 3초컷: 전치사 뒤·to do 앞·or not이 있으면 whether

4. provided (that) / as long as (~하는 조건으로) vs otherwise (그렇지 않으면)
   - provided that you register in advance / Register early; otherwise you may miss the discount.
   - 3초컷: '~을 조건으로'면 provided that · as long as, '그렇지 않으면'은 부사 otherwise

5. even if (~일지라도: 양보) vs only if (~하는 경우에만: 강한 조건)
   - Even if it costs more, we'll buy it. / We'll go only if the weather is fine.
   - 3초컷: 결과가 달라지지 않는 양보는 even if, 조건이 '오직 이때만'이면 only if

## 셀프 체크
- "금요일까지 제출하지 않으면" → unless you submit by Friday
- "비가 올 경우에 대비해" → in case it rains / "비상시에는" → in case of emergency
- "~할지 결정하다" → decide whether to ...
- "매달 구매하는 조건으로" → provided that they make a purchase
- "10명 미만이어도 진행" → even if fewer than ten register
"""
    quiz = [
        _q(
            "d12q1", "warmup", "unless = if not · 오답률 74%",
            "The scholarship will not be renewed _______ the recipient maintains a grade point average of at least 3.5.",
            ["if", "unless", "in case", "provided"], 1,
            "'학점 3.5를 유지하지 않으면' → unless. unless = if ... not.",
            "장학금이 갱신'되지 않을' 조건이 '학점 3.5 이상을 유지하지 않는 경우'이므로 '~하지 않으면'이라는 뜻의 unless(B)가 정답입니다. if를 쓰면 '유지하면 갱신되지 않는다'가 되어 뜻이 반대가 됩니다. in case는 '~에 대비해', provided는 '~을 조건으로'입니다. 따라서 unless(B)가 정답입니다.",
        ),
        _q(
            "d12q2", "warmup", "in case = ~에 대비해 · 오답률 68%",
            "Please keep a copy of your receipt _______ you need to request a refund later.",
            ["unless", "in case", "even if", "only if"], 1,
            "나중에 환불 요청할 경우'에 대비해' → in case.",
            "나중에 환불을 요청해야 할 상황에 '대비해' 영수증 사본을 보관하라는 뜻이므로 in case(B)가 정답입니다. unless는 '~하지 않으면', even if는 '~일지라도', only if는 '오직 ~하는 경우에만'입니다. 따라서 in case(B)가 정답입니다.",
        ),
        _q(
            "d12q3", "warmup", "in case of + 명사 · 오답률 66%",
            "_______ fire or other emergency, break the glass and use the emergency stairs.",
            ["In case", "In case of", "Unless", "Even if"], 1,
            "뒤에 fire(명사) → in case of. 절이면 in case.",
            "빈칸 뒤에 명사구 fire or other emergency가 오므로 '~의 경우에 대비하여'라는 전치사 In case of(B)가 정답입니다. In case는 뒤에 절(S+V)이 와야 하고, Unless와 Even if도 접속사라 절이 필요합니다. 따라서 in case of(B)가 정답입니다.",
        ),
        _q(
            "d12q4", "drill", "whether + to부정사 · 오답률 70%",
            "Before the product launch, the team must decide _______ to expand distribution to overseas markets.",
            ["if", "whether", "in case", "unless"], 1,
            "to expand 앞에는 whether. if는 to부정사 앞에 못 쓴다.",
            "to expand라는 to부정사 앞에서 '~할지'라는 뜻을 나타내는 whether(B)가 정답입니다. if는 to부정사 앞에 쓸 수 없습니다. in case와 unless는 조건·대비의 접속사라 이 구조에 맞지 않습니다. 따라서 whether(B)가 정답입니다.",
        ),
        _q(
            "d12q5", "drill", "provided that = ~을 조건으로 · 오답률 62%",
            "The promotion is available to all cardholders _______ they make at least one purchase per month.",
            ["unless", "provided that", "in case", "even if"], 1,
            "'매달 한 번 이상 구매'라는 조건 → provided that.",
            "매달 한 번 이상 구매한다는 '조건'을 달아 혜택이 제공된다는 문맥이므로 '~을 조건으로'라는 뜻의 provided that(B)이 정답입니다. unless는 '~하지 않으면', in case는 '~에 대비해', even if는 '~일지라도'라는 뜻입니다. 따라서 provided that(B)이 정답입니다.",
        ),
        _q(
            "d12q6", "drill", "otherwise = 그렇지 않으면 · 오답률 65%",
            "All applicants must submit their final transcripts; _______, their applications will be considered incomplete.",
            ["otherwise", "unless", "provided that", "in case"], 0,
            "문장 부사 '그렇지 않으면' → otherwise.",
            "세미콜론 뒤에서 '그렇지 않으면'이라는 말로 앞 문장의 결과를 이어 주는 문장 부사 otherwise(A)가 정답입니다. otherwise는 접속사가 아니므로 뒤에 절을 직접 이끌지 않으며, unless·provided that·in case는 접속사입니다. 따라서 otherwise(A)가 정답입니다.",
        ),
        _q(
            "d12q7", "drill", "even if = ~일지라도 · 오답률 63%",
            "The seminar will proceed as scheduled _______ fewer than ten people register in advance.",
            ["even if", "only if", "unless", "in case"], 0,
            "'10명 미만이 등록해도 진행' → even if(양보). only if는 '오직 ~때만'.",
            "사전 등록자가 10명 미만이더라도 세미나가 예정대로 진행된다는 양보의 문맥이므로 even if(A)가 정답입니다. only if를 쓰면 '10명 미만일 때만 진행된다'는 반대 뜻이 되고, unless는 '~하지 않으면', in case는 '~에 대비해'입니다. 따라서 even if(A)가 정답입니다.",
        ),
        _q(
            "d12q8", "drill", "provided that = 조건 · 오답률 60%",
            "The warranty covers free repairs _______ the damage results from normal use of the product.",
            ["unless", "provided that", "even if", "in case of"], 1,
            "'정상 사용으로 인한 손상'이라는 조건 → provided that.",
            "손상이 정상 사용으로 발생했다는 '조건' 아래 무상 수리를 보장한다는 문맥이므로 provided that(B)이 정답입니다. unless는 '~하지 않으면', even if는 '~일지라도', in case of는 '~의 경우에 대비해'라는 뜻입니다. 따라서 provided that(B)이 정답입니다.",
        ),
        _q(
            "d12q9", "drill", "only if = 오직 ~하는 경우에만 · 오답률 61%",
            "The bank will approve the loan _______ the applicant can provide sufficient collateral.",
            ["only if", "even if", "in case", "otherwise"], 0,
            "승인의 유일한 조건 → only if.",
            "담보를 충분히 제공할 수 있는 경우에'만' 대출을 승인하겠다는 강한 조건의 문맥이므로 only if(A)가 정답입니다. even if는 '~일지라도'라는 양보, in case는 '~에 대비해', otherwise는 '그렇지 않으면'이라는 부사입니다. 따라서 only if(A)가 정답입니다.",
        ),
        _q(
            "d12q10", "drill", "whether + or · 오답률 64%",
            "It is still unclear _______ the new regulation will take effect before or after the fiscal year ends.",
            ["if", "whether", "unless", "in case"], 1,
            "or와 함께 '~인지 아닌지' → whether. if는 or와 함께 쓰기 어렵다.",
            "whether는 '~인지'라는 명사절을 이끌며 or와 함께 쓰여 '~인지 아닌지'를 나타냅니다. if도 명사절을 이끌 수 있지만 whether ... or 구조에서는 whether(B)가 적절합니다. unless와 in case는 조건 접속사로 이 문맥에 맞지 않습니다. 따라서 whether(B)가 정답입니다.",
        ),
    ]
    return {
        "topic": "조건 부사절",
        "title": "unless vs in case: 조건 접속사 5쌍",
        "summary": "unless(~하지 않으면)와 in case(~에 대비해), if vs whether, provided that, even if vs only if — 조건과 양보가 뒤집히는 부사절 접속사 5쌍을 정리합니다.",
        "assignment_prompt": "unless와 in case의 뜻 차이를 보여 주는 문장을 하나씩 떠올려 한 줄로 적어 보세요.",
        "note_title": "Day 12 짝꿍 노트 · unless vs in case 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 13 · 실전 모의: Part 5 10문항 스프린트
# ---------------------------------------------------------------------------

def day13():
    note = """# Day 13 · 실전 3초컷 5대 함정 — 빨간펜 정리 노트

## 오늘의 3초컷 5쌍
1. 현재완료 have p.p. (for·since·over the past + 기간) vs 과거 (last·ago·yesterday)
   - Over the past three years, sales have increased. / Last year, sales increased.
   - 3초컷: for/since/over the past ~년 → 현재완료, last/ago/yesterday → 과거

2. one of the + 복수명사 + 단수동사 vs a number of + 복수명사 + 복수동사
   - One of the most cited reports predicts ... / A number of employees are ...
   - 3초컷: one of the 복수 → 단수 동사, a number of 복수 → 복수 동사, the number of 복수 → 단수 동사

3. 가정법 과거완료 도치 Had S p.p. (~했더라면) vs If S had p.p.
   - Had we known the price, we would have waited. / If we had known ...
   - 3초컷: If 없는 문두 Had + 주어 + p.p. → 가정법 과거완료 도치, 주절은 would have p.p.

4. 비교급 강조 much·far·even + 비교급 vs very + 원급 / 수량 표현
   - far more efficient than / a large number of invoices (가산 복수) / a large amount of budget (불가산)
   - 3초컷: 비교급 앞에는 much·far·even, '수'는 number of(가산 복수), '양'은 amount of(불가산)

5. 비즈니스 혼동 어휘: invoice / receipt / revenue / profit / warranty / reimburse / conform
   - invoice(지급 전 청구서) vs receipt(결제 후 영수증) / revenue(매출) vs profit(이익)
   - conform to(~에 따르다·준수하다) vs confirm(확인하다) / reimburse(지출 경비 상환) vs refund(구매 대금 환불)
   - 3초컷: 지급 전 invoice, 결제 후 receipt, 매출 revenue, 규정 준수 conform to

## 셀프 체크
- "지난 3년 동안 늘려 왔다" → Over the past three years, has increased
- "가장 많이 인용된 보고서 중 하나" → One of the most cited reports predicts
- "미리 알았더라면" → Had we known ...
- "훨씬 더 효율적인" → far more efficient
- "많은 수의 청구서" → a large number of invoices / "많은 양의 예산" → a large amount of the budget
"""
    quiz = [
        _q(
            "d13q1", "warmup", "현재완료 시제 · 오답률 71%",
            "Over the past three years, the company _______ its workforce in the Asian market by more than 40 percent.",
            ["increased", "has increased", "increases", "had increased"], 1,
            "Over the past three years → 현재완료 has increased.",
            "Over the past three years(지난 3년 동안)는 현재완료와 함께 쓰이는 대표적 시제 표현이므로 has increased(B)가 정답입니다. increased는 과거 시제라 현재까지 이어진 변화를 나타내기에 부족하고, increases는 현재형, had increased는 과거완료입니다. 따라서 has increased(B)가 정답입니다.",
        ),
        _q(
            "d13q2", "warmup", "one of the 복수 + 단수동사 · 오답률 68%",
            "One of the most frequently cited reports _______ that the global demand for solar panels will double by 2035.",
            ["predict", "predicts", "predicting", "to predict"], 1,
            "One of the 복수명사 → 동사는 단수 predicts.",
            "One of the most frequently cited reports 구조에서 주어의 핵심은 One(단수)이므로 동사는 단수형 predicts(B)가 정답입니다. reports는 of 뒤의 복수 명사로 동사의 수를 결정하지 않습니다. predict는 복수형, predicting은 분사, to predict는 부정사입니다. 따라서 predicts(B)가 정답입니다.",
        ),
        _q(
            "d13q3", "warmup", "가정법 과거완료 도치 · 오답률 74%",
            "Had the supplier notified us earlier, we _______ an alternative vendor in time for the product launch.",
            ["would find", "would have found", "will find", "had found"], 1,
            "문두 Had + 주어 + p.p. → 가정법 과거완료, 주절 would have p.p.",
            "If가 생략되고 Had가 문두로 도치된 가정법 과거완료 문장입니다. 과거 사실의 반대를 가정하므로 주절에는 would have found(B)가 와야 합니다. would find는 가정법 과거(현재 사실의 반대), will find는 직설법, had found는 과거완료입니다. 따라서 would have found(B)가 정답입니다.",
        ),
        _q(
            "d13q4", "drill", "비교급 강조 far more · 오답률 62%",
            "The new accounting software is far more _______ than the old system because it reconciles invoices automatically.",
            ["efficient", "efficiency", "efficiently", "efficiencies"], 0,
            "far more + 형용사 + than → efficient.",
            "far more ___ than 구조에서 비교급을 꾸미는 자리에는 형용사 efficient(A)가 와야 합니다. far는 비교급을 강조하는 부사입니다. efficiency는 명사, efficiently는 부사, efficiencies는 복수 명사로 모두 형용사 자리에 맞지 않습니다. 따라서 efficient(A)가 정답입니다.",
        ),
        _q(
            "d13q5", "drill", "a number of + 가산 복수 · 오답률 66%",
            "The accounting department needs to process a large _______ of invoices before the end of the quarter.",
            ["amount", "number", "many", "much"], 1,
            "invoices(가산 복수) → a large number of. amount는 불가산.",
            "invoices는 셀 수 있는 가산 복수 명사이므로 '많은 수의'라는 뜻의 a large number of(B)가 정답입니다. amount of는 불가산 명사와 함께 쓰고(예: a large amount of the budget), many와 much는 관사 a large 뒤에 바로 올 수 없습니다. 따라서 number(B)가 정답입니다.",
        ),
        _q(
            "d13q6", "drill", "invoice vs receipt · 오답률 64%",
            "Please verify that the total on the _______ matches the amount listed on your purchase order before issuing payment.",
            ["invoice", "receipt", "warranty", "agreement"], 0,
            "지급 전 대금 청구서 확인 → invoice. receipt는 결제 후 영수증.",
            "지급을 하기 전에 대금 청구 금액이 발주서와 일치하는지 확인하는 상황이므로 '청구서'라는 뜻의 invoice(A)가 정답입니다. receipt는 이미 결제했다는 '영수증', warranty는 '보증서', agreement는 '계약·합의'입니다. 지급 전에는 invoice, 지급 후에는 receipt로 기억하세요. 따라서 invoice(A)가 정답입니다.",
        ),
        _q(
            "d13q7", "drill", "revenue vs profit · 오답률 65%",
            "Although total _______ grew by 8 percent, the company's profit declined because of rising labor costs.",
            ["revenue", "profit", "expense", "capital"], 0,
            "매출이 늘었는데 이익이 줄었다 → revenue.",
            "매출(revenue)은 늘었지만 인건비 상승으로 이익(profit)이 줄었다는 대조 문맥이므로 revenue(A)가 정답입니다. profit은 '이익'으로 뒤에 나오는 profit declined와 중복되어 어색하고, expense는 '비용', capital은 '자본'입니다. 따라서 revenue(A)가 정답입니다.",
        ),
        _q(
            "d13q8", "drill", "conform to = 준수하다 · 오답률 63%",
            "All employees are expected to _______ with the company's data security policy when handling client information.",
            ["confirm", "conform", "inform", "perform"], 1,
            "conform to/with = ~에 따르다·준수하다. confirm은 '확인하다'.",
            "with와 함께 '회사 보안 정책을 준수하다'라는 뜻이므로 conform(B)이 정답입니다. conform to/with는 '~에 따르다, 준수하다'로 comply with와 비슷합니다. confirm은 '확인하다', inform은 '알리다', perform은 '수행하다'입니다. 따라서 conform(B)이 정답입니다.",
        ),
        _q(
            "d13q9", "drill", "warranty(제품 보증) · 오답률 60%",
            "The manufacturer offers a two-year _______ that covers parts and labor for any mechanical failure.",
            ["warranty", "discount", "refund", "receipt"], 0,
            "제품 보증서·보증 기간 → warranty. guarantee는 '보장·보증하다'.",
            "제조사가 부품과 수리에 대해 2년간 보증한다는 '제품 보증서·보증 기간'을 뜻하므로 warranty(A)가 정답입니다. guarantee는 '보증하다'라는 동사나 '보장'이라는 추상적 명사로 주로 쓰이고, discount는 '할인', refund는 '환불', receipt는 '영수증'입니다. 따라서 warranty(A)가 정답입니다.",
        ),
        _q(
            "d13q10", "drill", "reimburse = 경비 상환 · 오답률 62%",
            "Travel expenses incurred during business trips will be _______ to employees within ten business days.",
            ["refunded", "reimbursed", "returned", "replaced"], 1,
            "회사가 직원의 출장 경비를 '상환하다' → reimburse.",
            "직원이 출장 중 지출한 경비를 회사가 돌려주는 '상환'의 의미이므로 reimbursed(B)가 정답입니다. refunded는 소비자가 결제한 대금을 '환불'받을 때, returned는 물건을 '반납하다', replaced는 '교체하다'라는 뜻입니다. 따라서 reimbursed(B)가 정답입니다.",
        ),
    ]
    return {
        "topic": "실전 3초컷",
        "title": "실전 모의: Part 5 10문항 스프린트",
        "summary": "시제·수일치, 가정법 도치, 비교급·수량표현, 비즈니스 혼동 어휘, 전치사·접속사까지 — 실전 속도로 10문항을 풀며 14일 공식을 총점검하는 스프린트입니다.",
        "assignment_prompt": "오늘 10문항 중 가장 오래 걸렸던 문항의 함정 유형과 3초컷 기준을 한 줄로 적어 보세요.",
        "note_title": "Day 13 짝꿍 노트 · 실전 3초컷 5대 함정",
        "note_md": note,
        "quiz": quiz,
    }


# ---------------------------------------------------------------------------
# Day 14 · 파이널 누적 모의고사 (20문항)
# ---------------------------------------------------------------------------

def day14():
    note = """# Day 14 · 파이널 누적 모의고사 총복습 노트 5쌍

## 오늘의 3초컷 5쌍 (2주차 핵심 총정리)
1. despite (전치사 + 명사구) vs although (접속사 + 절)
   - despite the increase in costs / although costs increased
   - 3초컷: 뒤에 명사구 → despite, 뒤에 S+V → although

2. during (전치사 + 명사) vs while (접속사 + 절)
   - during the installation / while the technicians were installing
   - 3초컷: 뒤에 명사 → during, 뒤에 절 → while

3. both A and B (복수 동사) vs A as well as B (A에 수일치)
   - Both the local government and the firm have agreed. / The director, as well as the managers, is attending.
   - 3초컷: both A and B는 복수, A as well as B는 앞의 A에 수일치

4. what (선행사 없음) vs which/where (선행사 있음)
   - what the delivery team explained / the headquarters where the company was founded
   - 3초컷: 선행사가 없으면 what, 선행사가 있으면 which/that/where

5. unless (~하지 않으면) vs in case (~에 대비해)
   - unless the team approves / in case the network is lost
   - 3초컷: '~하지 않으면'은 unless, '혹시 ~할까 봐 대비'는 in case

## 완주 체크리스트
- Part 5는 빈칸 앞뒤의 '자리(품사·절·명사구)'를 먼저 보고, 그다음 뜻을 확인한다
- 헷갈리는 선택지는 3초컷 한 줄로 탈락시킨다

## 셀프 체크
- "비용 증가에도 불구하고" → Despite the increase in costs
- "설치하는 동안" → while the technicians were installing
- "이사국과 건설사 둘 다" → Both the local government and the construction firm have ...
- "배송팀이 설명한 것" → what the delivery team explained
- "승인하지 않으면" → unless the team approves
"""
    quiz = [
        _q(
            "d14q1", "drill", "Despite + 명사구 · 오답률 70%",
            "_______ the increase in production costs, the factory maintained its original pricing through the end of the year.",
            ["Although", "Despite", "Even though", "Because"], 1,
            "뒤에 the increase(명사구) → Despite.",
            "빈칸 뒤에 명사구 the increase in production costs가 오므로 전치사 Despite(B)가 정답입니다. Although, Even though, Because는 접속사라 뒤에 절(S+V)이 필요합니다. 따라서 Despite(B)가 정답입니다.",
        ),
        _q(
            "d14q2", "drill", "Although + 절 · 오답률 68%",
            "_______ the new branch had been open for only a month, it already exceeded its sales target.",
            ["Despite", "In spite of", "Although", "Due to"], 2,
            "뒤에 the new branch had been(절) → Although.",
            "빈칸 뒤에 the new branch had been open이라는 절이 오고 양보 문맥이므로 접속사 Although(C)가 정답입니다. Despite, In spite of, Due to는 전치사라 명사구가 필요합니다. 따라서 Although(C)가 정답입니다.",
        ),
        _q(
            "d14q3", "drill", "While + 절 · 오답률 66%",
            "_______ the technicians were installing the new server, the office temporarily lost its network connection.",
            ["During", "While", "For", "Throughout"], 1,
            "뒤에 the technicians were installing(절) → While.",
            "빈칸 뒤에 the technicians were installing the new server라는 절(주어+동사)이 오므로 접속사 While(B)이 정답입니다. During, For, Throughout는 전치사라 명사구가 와야 합니다. 따라서 While(B)이 정답입니다.",
        ),
        _q(
            "d14q4", "drill", "by = 마감 시점 · 오답률 64%",
            "Please return the signed contract _______ Friday so that we can begin the project on Monday.",
            ["until", "by", "during", "since"], 1,
            "금요일까지 '반환을 끝내야' → by.",
            "금요일까지 서명된 계약서를 '반환해야 한다'는 마감 시점의 의미이므로 by(B)가 정답입니다. until은 '~까지 계속하다'라는 지속의 의미라 반환 기한과 맞지 않습니다. during은 '~동안', since는 '~이후로'입니다. 따라서 by(B)가 정답입니다.",
        ),
        _q(
            "d14q5", "drill", "both A and B 복수 · 오답률 62%",
            "Both the local government and the construction firm _______ agreed to share the cost of the new bridge.",
            ["has", "have", "was", "is"], 1,
            "both A and B → 항상 복수 동사 have.",
            "both A and B 구조는 항상 복수 취급하므로 복수 동사 have(B)가 정답입니다. has, was, is는 단수 동사입니다. 따라서 have(B)가 정답입니다.",
        ),
        _q(
            "d14q6", "drill", "as well as는 앞 주어에 수일치 · 오답률 67%",
            "The director, as well as the department managers, _______ attending the industry conference in Berlin.",
            ["is", "are", "were", "have been"], 0,
            "A, as well as B → 동사는 A(The director, 단수)에 맞춰 is.",
            "A, as well as B, 구조에서 as well as 이하는 부가구이므로 동사는 앞의 주어 The director(단수)에 수일치해야 합니다. 따라서 is(A)가 정답입니다. are, were, have been은 복수 동사입니다. 따라서 is(A)가 정답입니다.",
        ),
        _q(
            "d14q7", "drill", "neither A nor B → B에 수일치 · 오답률 65%",
            "Neither the written proposal nor the oral presentation _______ sufficient to persuade the investors.",
            ["were", "are", "was", "have been"], 2,
            "가까운 B(the oral presentation, 단수)에 맞춰 was.",
            "neither A nor B 구조에서는 동사가 가까운 B에 수일치하므로 단수 명사 the oral presentation에 맞춰 was(C)가 정답입니다. were, are, have been은 복수 동사입니다. 따라서 was(C)가 정답입니다.",
        ),
        _q(
            "d14q8", "drill", "what(선행사 없음) · 오답률 69%",
            "The customer service manager was not satisfied with _______ the delivery team had explained about the delay.",
            ["that", "which", "what", "why"], 2,
            "전치사 with 뒤 + 선행사 없음 → what.",
            "전치사 with 뒤에서 '~한 것'이라는 뜻으로 선행사 없이 명사절을 이끄는 what(C)이 정답입니다. that과 which는 선행사가 있어야 하는 관계대명사이고, why는 the reason 같은 선행사가 있을 때 쓰는 관계부사입니다. 따라서 what(C)가 정답입니다.",
        ),
        _q(
            "d14q9", "drill", "장소 선행사 + 완전한 절 → where · 오답률 66%",
            "The headquarters _______ the company was founded in 1985 has been designated a historic building.",
            ["which", "where", "that", "what"], 1,
            "선행사 The headquarters(장소) + was founded(수동태로 완전) → where.",
            "선행사 The headquarters가 장소이고 뒤 절 the company was founded in 1985가 수동태로 완전하므로 관계부사 where(B)가 정답입니다. which와 that은 뒤 절에 주어나 목적어가 빠져 있을 때 쓰고, what은 선행사가 없을 때 씁니다. 따라서 where(B)가 정답입니다.",
        ),
        _q(
            "d14q10", "drill", "whose + 명사 · 오답률 63%",
            "The firm _______ headquarters are located in Zurich plans to open an office in Seoul next year.",
            ["who", "which", "whose", "where"], 2,
            "뒤에 명사 headquarters → 소유격 whose.",
            "빈칸 뒤에 명사 headquarters가 오고 '그 회사의 본사'라는 소유 관계를 나타내야 하므로 소유격 관계대명사 whose(C)가 정답입니다. who는 사람 주격, which는 사물 선행사 뒤에 명사가 아닌 절을 이끌고, where는 장소 관계부사입니다. 따라서 whose(C)가 정답입니다.",
        ),
        _q(
            "d14q11", "drill", "unless = if not · 오답률 70%",
            "The equipment will not be shipped _______ the quality control team approves the final inspection.",
            ["if", "unless", "in case", "provided"], 1,
            "'승인하지 않으면' 출고 안 됨 → unless.",
            "품질관리팀이 최종 검사를 '승인하지 않으면' 장비가 출고되지 않는다는 뜻이므로 unless(B)가 정답입니다. if를 쓰면 '승인하면 출고되지 않는다'가 되어 뜻이 반대가 됩니다. in case는 '~에 대비해', provided는 '~을 조건으로'입니다. 따라서 unless(B)가 정답입니다.",
        ),
        _q(
            "d14q12", "drill", "in case = ~에 대비해 · 오답률 64%",
            "Employees should save their work frequently _______ the network connection is suddenly lost.",
            ["unless", "in case", "even if", "only if"], 1,
            "네트워크가 끊길 상황'에 대비해' → in case.",
            "네트워크 연결이 갑자기 끊기는 상황에 '대비해' 자주 저장하라는 뜻이므로 in case(B)가 정답입니다. unless는 '~하지 않으면', even if는 '~일지라도', only if는 '오직 ~하는 경우에만'입니다. 따라서 in case(B)가 정답입니다.",
        ),
        _q(
            "d14q13", "drill", "whether + to부정사 · 오답률 62%",
            "The board has not yet decided _______ to extend the contract with the current logistics provider.",
            ["if", "whether", "unless", "in case"], 1,
            "to extend 앞 → whether. if는 to부정사 앞에 못 씀.",
            "to extend라는 to부정사 앞에서 '~할지'라는 뜻을 나타내는 whether(B)가 정답입니다. if는 to부정사 앞에 쓸 수 없고, unless와 in case는 조건 접속사라 이 구조에 맞지 않습니다. 따라서 whether(B)가 정답입니다.",
        ),
        _q(
            "d14q14", "drill", "Since + 현재완료 · 오답률 68%",
            "Since joining the trade alliance in 2021, the company _______ its exports to Southeast Asia every year.",
            ["doubles", "doubled", "has doubled", "had doubled"], 2,
            "Since ~ in 2021 → 현재완료 has doubled.",
            "Since joining the trade alliance in 2021은 현재완료와 함께 쓰여 '2021년 이후 지금까지 매년 두 배로 늘려 왔다'는 뜻을 나타내므로 has doubled(C)가 정답입니다. doubled는 과거, doubles는 현재, had doubled는 과거완료입니다. 따라서 has doubled(C)가 정답입니다.",
        ),
        _q(
            "d14q15", "drill", "one of the 복수 + 단수동사 · 오답률 66%",
            "The report notes that one of the biggest challenges facing the industry _______ the shortage of skilled engineers.",
            ["are", "is", "were", "have been"], 1,
            "One of the 복수명사 → 단수 동사 is.",
            "one of the biggest challenges 구조에서 주어의 핵심은 One(단수)이므로 동사는 단수형 is(B)가 정답입니다. challenges는 of 뒤의 복수 명사로 동사의 수를 결정하지 않습니다. are, were, have been은 복수 동사입니다. 따라서 is(B)가 정답입니다.",
        ),
        _q(
            "d14q16", "drill", "가정법 과거완료 도치 Had · 오답률 72%",
            "_______ the merger been approved earlier, the company would have avoided the financial losses last year.",
            ["If", "Had", "Have", "Were"], 1,
            "___ the merger been p.p. → Had + 주어 + been. If 생략 도치.",
            "과거 사실의 반대를 가정하며 If가 생략된 도치 구문입니다. 과거완료 had been이 문두로 나온 구조이므로 빈칸에는 Had(B)가 와야 합니다. If를 쓰면 if been approved라는 어색한 구조가 되어 that절이나 주어가 필요합니다. Have는 현재완료, Were는 가정법 과거 도치입니다. 따라서 Had(B)가 정답입니다.",
        ),
        _q(
            "d14q17", "drill", "amount of + 불가산 · 오답률 61%",
            "The committee allocated a large _______ of the budget to staff training and development.",
            ["number", "amount", "many", "few"], 1,
            "the budget(불가산) → a large amount of. number는 가산 복수.",
            "the budget은 셀 수 없는 불가산 명사이므로 '많은 양'을 뜻하는 a large amount of(B)가 정답입니다. number of는 가산 복수 명사와 함께 쓰고, many와 few는 가산 복수 명사 앞에만 옵니다. 따라서 amount(B)가 정답입니다.",
        ),
        _q(
            "d14q18", "drill", "명사 receipt · 오답률 60%",
            "The finance team needs the original _______ to process the reimbursement, so please keep it until the payment clears.",
            ["receipt", "receipts", "receive", "receptive"], 0,
            "the original ___ → 명사 단수 receipt.",
            "관사 the와 형용사 original 뒤에서 '영수증'이라는 명사가 필요하고, 단수로 받기 때문에 receipt(A)가 정답입니다. receipts는 복수 명사, receive는 동사, receptive는 '수용적인' 형용사입니다. 따라서 receipt(A)가 정답입니다.",
        ),
        _q(
            "d14q19", "drill", "병치(동명사) · 오답률 63%",
            "The renovation project focused on improving working conditions and _______ safety standards across the factory.",
            ["raising", "raise", "raised", "to raise"], 0,
            "전치사 on 뒤 동명사 병치: improving ... and raising.",
            "전치사 on 뒤에서 improving과 병치되는 동명사가 필요한 자리입니다. improving working conditions and raising safety standards가 되어야 하므로 raising(A)가 정답입니다. raise는 동사 원형, raised는 과거형·과거분사, to raise는 부정사라 전치사 on 뒤 병치에 맞지 않습니다. 따라서 raising(A)가 정답입니다.",
        ),
        _q(
            "d14q20", "drill", "refund = 환불 · 오답률 61%",
            "Because the shipment arrived with two damaged units, the buyer requested a full _______ of the purchase price.",
            ["refund", "revenue", "warranty", "invoice"], 0,
            "파손된 제품 구매대금 '환불' 요청 → refund.",
            "파손된 제품이 도착해 구매자가 구매 대금의 전액 '환불'을 요청했다는 문맥이므로 refund(A)가 정답입니다. revenue는 '매출', warranty는 '보증서', invoice는 '청구서'라는 뜻입니다. 따라서 refund(A)가 정답입니다.",
        ),
    ]
    return {
        "topic": "최종 점검",
        "title": "파이널 누적 모의고사 (20문항)",
        "summary": "2주차(Day 8–13) 핵심 함정과 1주차 어휘·문법을 총망라한 20문항 파이널 누적 모의고사로 14일 과정을 마무리합니다.",
        "assignment_prompt": "14일 완주 소감과 가장 오래 기억에 남는 3초컷 기준 하나를 한 줄로 적어 보세요.",
        "note_title": "Day 14 총복습 노트 · 파이널 누적 모의고사 5쌍",
        "note_md": note,
        "quiz": quiz,
    }


DAY_BUILDERS = {
    4: day4,
    5: day5,
    6: day6,
    7: day7,
    8: day8,
    9: day9,
    10: day10,
    11: day11,
    12: day12,
    13: day13,
    14: day14,
}


def build_seed_days(updated_at):
    """Return {str(day): day_dict} for Day 4–14 (locked previews with full content)."""
    days = {}
    for n, builder in DAY_BUILDERS.items():
        spec = builder()
        note = spec["note_md"]
        days[str(n)] = {
            "day": n,
            "week": 1 if n <= 7 else 2,
            "topic": spec["topic"],
            "title": spec["title"],
            "summary": spec["summary"],
            "locked": True,
            "upcoming": False,
            "assignment_prompt": spec["assignment_prompt"],
            "note_md": note,
            "quiz": spec["quiz"],
            "attachment": {
                "type": "note",
                "title": spec["note_title"],
                "filename": f"Day{n}_짝꿍노트.md",
                "content": note,
                "size": len(note.encode("utf-8")),
            },
            "updated_at": updated_at,
        }
    return days

