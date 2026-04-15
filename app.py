"""
甘蔗种植决策 Demo
帮助农民判断甘蔗种植风险等级
"""

import pandas as pd
import numpy as np
import streamlit as st

def calculate_price_volatility(prices):
    """计算价格波动系数（标准差/均值）"""
    if len(prices) < 2:
        return 0.1
    return np.std(prices) / np.mean(prices)

def calculate_area_change_rate(area_data, region):
    """计算种植面积变化率"""
    region_data = area_data[area_data['region'] == region]
    if len(region_data) < 2:
        return 0.0
    current = region_data.iloc[-1]['area_thousand_hectares']
    previous = region_data.iloc[-2]['area_thousand_hectares']
    return (current - previous) / previous

def predict_risk_level(area_change_rate, price_volatility):
    """
    预测风险等级
    公式：风险 = 种植面积变化率 × 价格波动系数
    面积增加 → 供给增加 → 价格可能下跌 → 风险上升
    """
    # 面积增加时风险上升（负面积变化率意味着减产，风险降低）
    risk_factor = -area_change_rate * (1 + price_volatility)

    # 转换为风险等级 0-100
    risk_score = max(0, min(100, risk_factor * 100))

    # 判断风险等级
    if risk_score >= 60:
        return "高风险", risk_score, "种植面积大幅增加，预计价格下跌风险大，建议减少种植或观望"
    elif risk_score >= 30:
        return "中等风险", risk_score, "种植面积有所增加，价格有下跌可能，建议适度控制种植规模"
    else:
        return "低风险", risk_score, "种植面积减少或稳定，价格走势相对乐观，可考虑正常种植"

@st.cache_data
def load_price_data():
    return pd.read_csv('data/sugarcane_prices.csv')

@st.cache_data
def load_area_data():
    return pd.read_csv('data/sugarcane_area.csv')

def main():
    st.set_page_config(
        page_title="甘蔗种植决策助手",
        page_icon="🌾",
        layout="wide"
    )

    st.title("🌾 甘蔗种植决策助手")
    st.markdown("""
    **帮助农民判断甘蔗种植风险**

    本工具基于历史价格走势和种植面积数据，预测甘蔗种植的风险等级。
    数据来源：国家统计局、一亩田、农业农村部
    """)

    # 加载数据
    price_data = load_price_data()
    area_data = load_area_data()

    # 侧边栏：用户选择
    st.sidebar.header("选择参数")

    # 作物选择（目前只有甘蔗）
    crop = st.sidebar.selectbox("选择作物", ["甘蔗"], index=0)

    # 地区选择
    regions = price_data['region'].unique().tolist()
    region = st.sidebar.selectbox("选择地区", regions, index=0)

    # 数据类型选择
    price_type = st.sidebar.radio("价格类型", ["产地价格", "批发价格"])
    price_type_code = "产地" if price_type == "产地价格" else "批发"

    # 主面板：展示数据
    col1, col2 = st.columns(2)

    with col1:
        st.subheader(f"📊 {region} 甘蔗价格走势")

        # 筛选数据
        filtered_data = price_data[
            (price_data['region'] == region) &
            (price_data['price_type'] == price_type_code)
        ]

        if len(filtered_data) > 0:
            # 绘制价格走势图
            st.line_chart(
                filtered_data.set_index('date')['price_yuan_per_jin'],
                height=300
            )

            # 显示最新价格
            latest_price = filtered_data.iloc[-1]['price_yuan_per_jin']
            latest_date = filtered_data.iloc[-1]['date']
            st.metric(
                f"当前价格 ({latest_date})",
                f"{latest_price:.2f} 元/斤",
                delta=None
            )

            # 价格波动系数
            volatility = calculate_price_volatility(
                filtered_data['price_yuan_per_jin'].values
            )
            st.info(f"价格波动系数: {volatility:.2%}")
        else:
            st.warning("暂无该地区数据")

    with col2:
        st.subheader(f"📈 {region} 种植面积变化")

        # 显示种植面积数据
        area_filtered = area_data[area_data['region'] == region]
        if len(area_filtered) > 0:
            st.bar_chart(
                area_filtered.set_index('year')['area_thousand_hectares'],
                height=300
            )

            # 计算面积变化率
            area_change = calculate_area_change_rate(area_data, region)
            current_area = area_filtered.iloc[-1]['area_thousand_hectares']

            st.metric(
                f"当前种植面积",
                f"{current_area:.1f} 千公顷",
                delta=f"{area_change:.1%}"
            )

            # 显示产量
            current_prod = area_filtered.iloc[-1]['production_ten_thousand_tons']
            st.info(f"当前产量: {current_prod:.1f} 万吨")
        else:
            st.warning("暂无该地区数据")

    # 预测按钮
    st.markdown("---")
    st.subheader("🚨 种植风险预测")

    if st.button("计算风险等级", type="primary"):
        # 获取参数
        area_change_rate = calculate_area_change_rate(area_data, region)
        price_volatility = calculate_price_volatility(
            filtered_data['price_yuan_per_jin'].values
        )

        # 预测
        risk_level, risk_score, advice = predict_risk_level(
            area_change_rate, price_volatility
        )

        # 显示结果
        if risk_level == "高风险":
            st.error(f"⚠️ 风险等级: **{risk_level}** (风险分数: {risk_score:.0f})")
        elif risk_level == "中等风险":
            st.warning(f"⚡ 风险等级: **{risk_level}** (风险分数: {risk_score:.0f})")
        else:
            st.success(f"✅ 风险等级: **{risk_level}** (风险分数: {risk_score:.0f})")

        st.markdown(f"**建议:** {advice}")

        # 显示计算详情
        with st.expander("查看计算详情"):
            st.markdown(f"""
            **预测公式:** 风险 = -种植面积变化率 × (1 + 价格波动系数)

            **输入参数:**
            - 种植面积变化率: {area_change_rate:.2%}
            - 价格波动系数: {price_volatility:.2%}

            **计算过程:**
            - 风险因子 = -{area_change_rate:.2%} × (1 + {price_volatility:.2%}) = {-area_change_rate * (1 + price_volatility):.2%}
            - 风险分数 = {-area_change_rate * (1 + price_volatility) * 100:.0f}

            **说明:**
            - 面积增加 → 供给增加 → 价格可能下跌 → 风险上升
            - 面积减少 → 供给减少 → 价格可能上涨 → 风险降低
            - 价格波动大 → 市场不稳定 → 风险放大
            """)

    # 数据来源说明
    st.markdown("---")
    st.markdown("""
    ### 📋 数据来源

    | 数据类型 | 来源 | 说明 |
    |---------|------|------|
    | 种植面积、产量 | 国家统计局 | 2020-2024年官方数据 |
    | 产地价格 | 一亩田 | 实时市场报价 |
    | 批发价格 | 北京新发地 | 批发市场行情 |

    **注意:** 本 Demo 仅供参考，实际种植决策请结合更多因素考虑。
    """)

    # 关于本项目
    with st.expander("关于本项目"):
        st.markdown("""
        **甘蔗种植决策助手** 是一个帮助农民减少滞销风险的工具。

        **问题:** 农民盲目种植，导致供过于求、价格暴跌、滞销频发。

        **解决方案:** 通过预测价格走势和风险等级，帮助农民在种植前做出更明智的决策。

        **技术栈:** Python + Streamlit

        **GitHub:** 待发布

        **作者:** Claude Code + 用户
        """)

if __name__ == "__main__":
    main()