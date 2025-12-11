import streamlit as st
import math

# 페이지 설정
st.set_page_config(page_title="공동주택 피난 소요시간 계산기", page_icon="🏢")

def calculate_evacuation_time(max_floor, floor_area, floor_height, num_stairs, num_elevators, num_safety_zones):
    # === 1. 상수 설정 (SFPE 핸드북 및 국내 논문 기반) ===
    DENSITY = 18.6
    STAIR_WIDTH = 1.2
    SPECIFIC_FLOW = 1.0
    VERTICAL_SPEED = 0.5
    ELEV_CAPACITY = 20
    ELEV_SPEED = 3.5
    ELEV_DELAY = 30

    # === 2. 재실자 수 및 분포 계산 ===
    if floor_area <= 0:
        return None, None, None, 0, 0, 0

    people_per_floor = floor_area / DENSITY
    total_floors_to_evacuate = max_floor - 1
    total_people = people_per_floor * total_floors_to_evacuate

    if num_elevators > 0:
        ratio_elev = 0.1
        ratio_stair = 0.9
    else:
        ratio_elev = 0.0
        ratio_stair = 1.0

    total_people_elev = total_people * ratio_elev
    total_people_stair = total_people * ratio_stair
    
    people_stair_per_floor = total_people_stair / total_floors_to_evacuate if total_floors_to_evacuate > 0 else 0

    # === 3. 피난안전구역 위치 산정 ===
    safety_zones = []
    if num_safety_zones > 0:
        interval = max_floor / (num_safety_zones + 1)
        for i in range(1, num_safety_zones + 1):
            safety_zones.append(math.floor(interval * i))
    
    destinations = [1] + sorted(safety_zones)

    # === 4. 계산 로직 (수 계산법) ===
    
    # [결과 1] 피난안전구역(또는 1층)까지
    max_safety_zone_time = 0
    for i in range(len(destinations)):
        dest_floor = destinations[i]
        if i == len(destinations) - 1:
            start_floor = max_floor
        else:
            start_floor = destinations[i+1]
        
        zone_height_floors = start_floor - dest_floor
        if zone_height_floors <= 0: continue

        zone_population = zone_height_floors * people_stair_per_floor
        dist_m = zone_height_floors * floor_height
        t_travel = dist_m / VERTICAL_SPEED
        capacity = STAIR_WIDTH * SPECIFIC_FLOW * num_stairs
        
        if capacity > 0:
            t_flow = zone_population / capacity
        else:
            t_flow = 999999 

        zone_total_time = t_travel + t_flow
        if zone_total_time > max_safety_zone_time:
            max_safety_zone_time = zone_total_time

    # [결과 2] 1층까지 완전 대피
    dist_total = (max_floor - 1) * floor_height
    t_travel_ground = dist_total / VERTICAL_SPEED
    
    capacity_stair = STAIR_WIDTH * SPECIFIC_FLOW * num_stairs
    if capacity_stair > 0:
        t_flow_ground = total_people_stair / capacity_stair
    else:
        t_flow_ground = 999999
        
    time_stair_ground = t_travel_ground + t_flow_ground

    if num_elevators > 0 and total_people_elev > 0:
        avg_dist_elev = (max_floor * floor_height) / 2
        rtt = (avg_dist_elev / ELEV_SPEED) * 2 + (ELEV_DELAY * 2)
        trips = math.ceil(total_people_elev / (ELEV_CAPACITY * num_elevators))
        time_elev_ground = trips * rtt
    else:
        time_elev_ground = 0

    final_ground_time = max(time_stair_ground, time_elev_ground)
    determinant = "승강기 수송 시간" if time_elev_ground > time_stair_ground else "계단 이동 시간"

    return max_safety_zone_time, final_ground_time, safety_zones, int(total_people), int(total_people_stair), int(total_people_elev), determinant

# --- UI 구성 ---
st.title("🏢 공동주택 피난 소요시간 계산기")
st.markdown("SFPE 수 계산 모델(Hydraulic Model)을 기반으로 피난 시간을 예측합니다.")

with st.sidebar:
    st.header("입력 변수 설정")
    max_floor = st.number_input("최고 층수 (층)", min_value=2, value=50)
    floor_area = st.number_input("기준층 거실 면적 (㎡)", min_value=10.0, value=1200.0)
    floor_height = st.number_input("층고 (m)", min_value=2.0, value=3.0, step=0.1)
    
    st.markdown("---")
    st.subheader("피난 시설")
    num_safety_zones = st.number_input("피난안전구역 개수 (개소)", min_value=0, value=1)
    num_stairs = st.number_input("피난계단 개수 (개소)", min_value=1, value=2)
    num_elevators = st.number_input("피난용 승강기 개수 (대)", min_value=0, value=1)
    
    run_btn = st.button("시뮬레이션 실행", type="primary")

if run_btn:
    t_safety, t_ground, zones, tot_p, st_p, el_p, det = calculate_evacuation_time(
        max_floor, floor_area, floor_height, num_stairs, num_elevators, num_safety_zones
    )

    st.divider()
    st.subheader("📊 시뮬레이션 결과")
    
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"**총 재실자 수**\n\n{tot_p:,} 명")
    with col2:
        zone_str = f"{zones} 층" if zones else "없음"
        st.info(f"**피난안전구역 위치**\n\n{zone_str}")

    st.write(f"- 피난 분류: 계단 이용 {st_p:,}명 (90%), 승강기 이용 {el_p:,}명 (10%)")
    
    st.markdown("### 1. 1차 대피 소요시간 (안전구역까지)")
    st.success(f"⏱️ **약 {t_safety/60:.1f} 분 ({int(t_safety)} 초)**")
    st.caption("건물 내 모든 재실자가 가장 가까운 아래쪽 안전구역(또는 1층)에 도착하는 시간")

    st.markdown("### 2. 최종 대피 소요시간 (지상 1층까지)")
    st.error(f"⏱️ **약 {t_ground/60:.1f} 분 ({int(t_ground)} 초)**")
    st.caption(f"결정 요인: {det}이 전체 피난 시간을 결정함")
    
    st.warning("※ 본 결과는 근사치이며, 실제 정밀 시뮬레이션(Pathfinder 등) 결과와는 차이가 있을 수 있습니다.")