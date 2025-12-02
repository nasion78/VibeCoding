import streamlit as st
import pandas as pd
import math

# --- 페이지 설정 ---
st.set_page_config(layout="wide", page_title="제주대병원 응급의료센터 시뮬레이터")

st.title("🏥 2025년 지역응급의료센터 평가 시뮬레이터")
st.markdown("**대상:** 제주대학교병원 (지역응급의료센터 기준) | **기반:** 2025년도 평가 기준집")
st.divider()

# --- 사이드바: 입력 변수 (INPUT DATA) ---
with st.sidebar:
    st.header("1. 기초 데이터 입력")
    
    # 1. 공통/환자 정보
    with st.expander("① 환자 및 운영 정보", expanded=True):
        days = st.number_input("평가 대상 기간 (일)", value=365)
        total_patients = st.number_input("연간 총 내원 환자 수 (명)", value=47450, step=100)
        daily_patients = total_patients / days
        st.caption(f"💡 일평균 환자 수: {daily_patients:.2f}명")
        
        beds = st.number_input("응급실 기준 병상 수", value=28)
        total_stay_time = st.number_input("연간 환자 재실시간 총합 (시간)", value=180000, step=1000)

    # 2. 인력 정보
    with st.expander("② 의료 인력 정보", expanded=True):
        nurses = st.number_input("전담 간호사 수 (명)", value=45)
        nurse_career_3yr = st.number_input("3년 이상 경력 간호사 (명)", value=20)
        nurse_local_2yr = st.number_input("현 병원 2년 이상 근속 (명)", value=25)
        specialists = st.number_input("전담 전문의 수 (명)", value=10)

    # 3. 중증/진료 정보
    with st.expander("③ 중증 및 진료 실적"):
        severe_weighted = st.number_input("중증상병 환자 수(가중치 적용)", value=5000)
        severe_stay_time_avg = st.number_input("중증환자 평균 재실시간 (시간)", value=5.5, step=0.1)
        final_tx_need = st.number_input("최종치료 필요 환자 수", value=1000)
        final_tx_done = st.number_input("최종치료 제공 건수", value=850)

    # 4. 수가 정보
    with st.expander("④ 수가 매출 정보"):
        revenue_base = st.number_input("가산 적용 대상 연간 매출액 (원)", value=5000000000, step=100000000, format="%d")

# --- 메인 함수: 계산 로직 ---

def calc_grade(val, cutoffs):
    """값과 기준점(리스트)을 받아 등급을 반환하는 함수"""
    for i, cut in enumerate(cutoffs):
        if val <= cut:
            return i + 1
    return len(cutoffs) + 1

def calc_grade_reverse(val, cutoffs):
    """값이 클수록 좋은 지표(%)의 등급 반환"""
    for i, cut in enumerate(cutoffs):
        if val >= cut:
            return i + 1
    return len(cutoffs) + 1

# 1. 전담 간호사 (효과성 1-3) 
nurse_rph = daily_patients / nurses # 1인당 환자수
nurse_grade = calc_grade(nurse_rph, [2.7, 3.2, 4.1, 4.9]) # 지역센터 기준

# 2. 간호 전문성 (효과성 1-5) 
nurse_prof_score = ((nurse_career_3yr * 0.5) + (nurse_local_2yr * 0.5)) / nurses * 100
nurse_prof_grade = calc_grade_reverse(nurse_prof_score, [50.0, 40.0, 30.0, 15.0])

# 3. 전담 전문의 (효과성 1-2) [cite: 776]
doc_rph = daily_patients / specialists
doc_grade = calc_grade(doc_rph, [11.0, 15.1, 22.0, 27.5])

# 4. 병상포화 지수 (적시성 1-1) [cite: 817]
bed_occupancy = (total_stay_time / (beds * 24 * 365)) * 100
bed_grade = calc_grade(bed_occupancy, [80, 100, 120, 140])

# 5. 중증환자 재실시간 (적시성 1-2) [cite: 820]
severe_stay_grade = calc_grade(severe_stay_time_avg, [5.0, 5.5, 6.0]) # 6시간 초과는 4등급

# 6. 중증상병 구성비 (기능성 1-2) [cite: 825]
severe_ratio = (severe_weighted / total_patients) * 100
severe_ratio_grade = calc_grade_reverse(severe_ratio, [8.0, 5.0, 3.0])

# 7. 최종치료 제공률 (기능성 1-3) [cite: 827]
final_tx_rate = (final_tx_done / final_tx_need) * 100
final_tx_grade = calc_grade_reverse(final_tx_rate, [87.0, 80.0, 65.0])

# --- 간호등급 수가 가산 계산  ---
# 기준: 연간 환자수 / 간호사 수
nursing_fee_ratio = total_patients / nurses
if nursing_fee_ratio < 730: fee_grade, fee_rate = 1, 0.4
elif nursing_fee_ratio < 920: fee_grade, fee_rate = 2, 0.3
elif nursing_fee_ratio < 1124: fee_grade, fee_rate = 3, 0.2
elif nursing_fee_ratio < 1285: fee_grade, fee_rate = 4, 0.15
elif nursing_fee_ratio < 1460: fee_grade, fee_rate = 5, 0.1
elif nursing_fee_ratio < 1825: fee_grade, fee_rate = 6, 0.05
elif nursing_fee_ratio < 2190: fee_grade, fee_rate = 7, 0.0
elif nursing_fee_ratio < 2920: fee_grade, fee_rate = 8, -0.1
else: fee_grade, fee_rate = 9, -0.2

expected_extra_revenue = revenue_base * fee_rate

# --- 대시보드 출력 ---

# Row 1: 핵심 요약
st.subheader("📊 종합 시뮬레이션 결과")
col1, col2, col3 = st.columns(3)
with col1:
    st.info(f"**간호 평가 등급**\n# {nurse_grade}등급")
    st.write(f"(1인당 환자: {nurse_rph:.2f}명)")
with col2:
    st.success(f"**간호 수가 등급 (가산)**\n# {fee_grade}등급 (가산율 {fee_rate*100:.0f}%)")
    st.write(f"기준비율: 1:{int(nursing_fee_ratio)}")
with col3:
    st.warning(f"**예상 추가 수익금**\n# {expected_extra_revenue:,.0f} 원")
    st.write("연간 기준 예상액")

st.divider()

# Row 2: 상세 지표 탭
tab1, tab2, tab3 = st.tabs(["👩‍⚕️ 인력(효과성)", "⏱️ 운영(적시성)", "🏥 기능(중증도)"])

with tab1:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("전담 간호사 (1-3)", f"{nurse_grade}등급", f"{nurse_rph:.2f}명/인")
        if nurse_grade > 1:
            req_nurse = math.ceil(daily_patients / 2.7)
            st.caption(f"🚨 1등급까지 **{req_nurse - nurses}명** 부족")
    with c2:
        st.metric("간호 전문성 (1-5)", f"{nurse_prof_grade}등급", f"{nurse_prof_score:.1f}%")
        st.caption("경력 3년↑ & 근속 2년↑ 비율")
    with c3:
        st.metric("전담 전문의 (1-2)", f"{doc_grade}등급", f"{doc_rph:.2f}명/인")
        if doc_grade > 1:
            req_doc = math.ceil(daily_patients / 11.0)
            st.caption(f"🚨 1등급까지 **{req_doc - specialists}명** 부족")

with tab2:
    c1, c2 = st.columns(2)
    with c1:
        st.metric("병상포화 지수 (1-1)", f"{bed_grade}등급", f"{bed_occupancy:.1f}%")
        st.caption("기준: 80% 미만 1등급")
    with c2:
        st.metric("중증환자 재실시간 (1-2)", f"{severe_stay_grade}등급", f"{severe_stay_time_avg}시간")
        st.caption("기준: 5시간 이하 1등급")

with tab3:
    c1, c2 = st.columns(2)
    with c1:
        st.metric("중증상병 구성비 (1-2)", f"{severe_ratio_grade}등급", f"{severe_ratio:.1f}%")
        st.caption("지역센터 1등급 기준: 8.0% 이상")
    with c2:
        st.metric("최종치료 제공률 (1-3)", f"{final_tx_grade}등급", f"{final_tx_rate:.1f}%")
        st.caption("지역센터 1등급 기준: 87.0% 이상")

# --- 컨설팅 코멘트 자동 생성 ---
st.divider()
st.subheader("💡 AI 컨설턴트 분석 코멘트")

advice = []
# 간호 인력 조언
if nurse_grade > 1:
    needed = math.ceil(daily_patients / 2.7) - nurses
    advice.append(f"- **[간호인력]** 현재 **{nurse_grade}등급**입니다. 1등급 달성을 위해 **{needed}명**의 추가 채용이 필요합니다.")
if fee_grade > 2:
    target_fee_nurse = math.ceil(total_patients / 920) # 2등급 커트라인
    advice.append(f"- **[수익성]** 현재 수가 가산 **{fee_grade}등급(20%)** 구간입니다. 간호사 **{target_fee_nurse - nurses}명**을 더 채용하면 **30% 가산 구간**에 진입하여 수익이 증대될 수 있습니다.")
if nurse_prof_grade > 1:
    advice.append(f"- **[전문성]** 경력 간호사 비율이 낮습니다. 신규 채용보다는 **경력직 유지**나 타 부서 경력직 순환 근무가 시급합니다.")

# 의사 인력 조언
if doc_grade > 1:
    doc_needed = math.ceil(daily_patients / 11.0) - specialists
    advice.append(f"- **[전문의]** 1등급 기준(11.0명 이하) 달성을 위해 전문의 **{doc_needed}명** 충원이 필요합니다.")

# 운영 조언
if bed_grade >= 3:
    advice.append(f"- **[과밀화 경고]** 병상 포화도가 **{bed_occupancy:.1f}%**로 높습니다. 체류시간 단축을 위한 전원 활성화 또는 입원 결정 프로세스 개선이 필요합니다.")

if not advice:
    st.success("🎉 현재 모든 주요 지표가 우수한 수준(1등급)으로 관리되고 있습니다.")
else:
    for item in advice:
        st.markdown(item)