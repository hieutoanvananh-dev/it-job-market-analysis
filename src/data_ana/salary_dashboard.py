"""Salary views with visible provenance for observed, estimated and NaN rows."""
from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from data_ana.analytics import prepare_jobs, summary, explode
from data_ana.cv_matching import minimum_experience
from data_ana.salary import monthly_salary_label
from data_ana.salary_estimation import GROUP_LABELS, add_salary_estimates, role_family
from data_ana.utils import LEVEL_KEYWORDS

COLORS = {"A": "#18b99a", "B": "#f0ad4e", "C": "#94a3b8"}


def show_salary_detail(row) -> None:
    st.markdown("**Mức lương & căn cứ đối chiếu**")
    group = row.get("salary_group", "C")
    st.markdown(f'<span style="display:inline-block;color:{COLORS[group]};border:1px solid {COLORS[group]};border-radius:20px;padding:4px 12px;font-size:13px">{GROUP_LABELS[group]}</span>', unsafe_allow_html=True)
    st.markdown(f"### {row.get('salary_display', 'NULL')}")
    if group == "C":
        st.markdown("**Vì sao lương là NULL?**")
        st.info(row["salary_estimate_reason"])
    else:
        st.caption(row.get("salary_estimate_reason", ""))
    if group == "A":
        st.write("VND/tháng: " + row.get("salary_vnd", ""))
        st.caption(row.get("salary_observed_evidence", ""))
    elif row.get("salary_peers"):
        st.caption(f"{row['salary_role']} · {row['salary_experience_band']} · {row.get('location', '')} · {row['salary_peer_count']} tin đối chiếu")
        peers = pd.DataFrame(row["salary_peers"])
        if peers.empty:
            return
        peers["Lương công khai / tháng"] = [monthly_salary_label(a, b) for a, b in zip(peers.salary_min, peers.salary_max)]
        peers["Thu thập"] = pd.to_datetime(peers.scraped_at, utc=True, errors="coerce").dt.strftime("%d/%m/%Y")
        table = peers.rename(columns={"title": "Vị trí", "company": "Công ty", "source": "Website", "similarity": "Tương đồng (%)", "url": "Tin gốc"})
        st.dataframe(table[["Vị trí", "Lương công khai / tháng", "Công ty", "Website", "Tương đồng (%)", "Thu thập", "Tin gốc"]], hide_index=True, use_container_width=True,
            column_config={"Tin gốc": st.column_config.LinkColumn(display_text="Mở tin"), "Vị trí": st.column_config.TextColumn(width="medium"), "Lương công khai / tháng": st.column_config.TextColumn(width="large")})
        if group == "C":
            return
        values = [dict(label="≈ Ước tính cho tin này", low=row["salary_estimate_min"]/1e6, high=row["salary_estimate_max"]/1e6, kind="Ước tính")]
        values += [dict(label=f"{p['company']} · {p['title']}", low=p["salary_min"]/1e6, high=p["salary_max"]/1e6, kind="Công khai") for p in row["salary_peers"]]
        data = pd.DataFrame(values)
        chart = alt.Chart(data).mark_rule(strokeWidth=8, opacity=.85).encode(
            y=alt.Y("label:N", title=None, sort=data.label.tolist(), axis=alt.Axis(labelLimit=260)),
            x=alt.X("low:Q", title="Khoảng lương (triệu VND/tháng)", scale=alt.Scale(zero=True)), x2="high:Q",
            color=alt.Color("kind:N", title=None, scale=alt.Scale(domain=["Công khai", "Ước tính"], range=[COLORS["A"], COLORS["B"]])),
            tooltip=[alt.Tooltip("label:N", title="Tin"), alt.Tooltip("kind:N", title="Nguồn"), alt.Tooltip("low:Q", title="Từ (triệu)", format=".1f"), alt.Tooltip("high:Q", title="Đến (triệu)", format=".1f")])
        st.altair_chart(chart.properties(height=max(180, len(data)*38)), use_container_width=True)


YEAR_BANDS = ["<1 năm", "1–2 năm", "3–4 năm", "5–8 năm", ">8 năm"]


def role_salary_matrix(df):
    pay = df.loc[df.salary_midpoint.notna(), ["title", "requirements", "salary_midpoint"]].copy()
    pay["role"] = pay.title.map(role_family).replace("", "Chưa phân loại vị trí")
    years = []
    for row in pay.itertuples():
        # Pass only the text so Intern/Fresher alone never implies zero years.
        minimum, _ = minimum_experience({"requirements": row.requirements})
        if minimum is None:
            minimum, _ = minimum_experience({"requirements": row.title})
        years.append(minimum)
    def band(value):
        if value is None:
            return "Chưa rõ"
        for upper, label in zip([1, 3, 5], YEAR_BANDS):
            if value < upper:
                return label
        return YEAR_BANDS[3] if value <= 8 else YEAR_BANDS[4]
    pay["band"] = [band(value) for value in years]
    pay["millions"] = pay.salary_midpoint / 1e6
    groups = pay.groupby(["role", "band"]).millions
    overall = pay.groupby("role").millions
    columns = [*YEAR_BANDS, "Chưa rõ"]
    medians = groups.median().unstack().reindex(columns=columns)
    counts = groups.count().unstack().reindex(columns=columns).fillna(0).astype(int)
    medians.insert(0, "Chung", overall.median())
    counts.insert(0, "Chung", overall.count())
    return medians.round(2), counts


def show_role_salary(df):
    st.subheader("Mức lương IT theo vị trí và kinh nghiệm")
    medians, counts = role_salary_matrix(df)
    if medians.empty:
        st.info("Bộ lọc hiện tại chưa có tin đủ khoảng lương để so sánh theo vị trí.")
        return
    st.caption("Trung vị của điểm giữa khoảng lương, triệu đồng/tháng. Cột Chung tính trên toàn bộ tin đủ khoảng lương của từng vị trí, kể cả tin chưa rõ số năm kinh nghiệm.")
    description, table = st.columns([2, 3])
    fmt = lambda value: f"{value:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    with description:
        st.markdown("**So sánh trong mẫu đang xem**")
        roles = medians.drop(index="Chưa phân loại vị trí", errors="ignore")

        def comparison(values, column):
            high, low = values.index[0], values.index[-1]
            high_pay, low_pay = values.iloc[0], values.iloc[-1]
            first = f"**{high}** ({counts.at[high, column]} tin)"
            second = f"**{low}** ({counts.at[low, column]} tin)"
            if high_pay == low_pay:
                return f"{first} và {second} cùng đạt **{fmt(high_pay)} triệu đồng/tháng**."
            return (f"{first} đạt **{fmt(high_pay)} triệu đồng/tháng**, cao hơn "
                    f"{second} ở mức **{fmt(low_pay)} triệu đồng/tháng**. "
                    f"Chênh lệch trung vị là **{fmt(high_pay - low_pay)} triệu đồng/tháng**.")

        overall = roles["Chung"].sort_values(ascending=False)
        if len(overall) >= 2:
            st.markdown(f"Xét trung vị chung của **{len(overall)} vị trí** trong bộ lọc hiện tại, "
                        + comparison(overall, "Chung"))
        elif len(overall) == 1:
            role = overall.index[0]
            st.write(f"{role} là vị trí duy nhất đã phân loại có khoảng lương trong bộ lọc này, với trung vị {fmt(overall.iloc[0])} triệu đồng/tháng ({counts.at[role, 'Chung']} tin).")
        else:
            st.caption("Các tin đủ khoảng lương trong bộ lọc này đều chưa phân loại được vị trí.")

        families = {
            "Phát triển phần mềm": ["Phát triển Backend", "Phát triển Frontend", "Phát triển Fullstack", "Phát triển di động"],
            "Dữ liệu và AI": ["Kỹ sư dữ liệu", "Phân tích dữ liệu", "AI / Machine Learning"],
            "Quản lý": ["Quản lý kỹ thuật", "Quản lý sản phẩm", "Quản lý dự án"],
        }
        for family, members in families.items():
            values = overall[overall.index.isin(members)]
            if len(values) >= 2:
                st.markdown(f"**{family}.** Trong {len(values)} vị trí có dữ liệu của nhóm này, "
                            + comparison(values, "Chung"))

        for band in YEAR_BANDS:
            values = roles[band].dropna().sort_values(ascending=False)
            if len(values) >= 2:
                st.markdown(f"**Cùng yêu cầu {band} kinh nghiệm.** " + comparison(values, band))
        if (roles[YEAR_BANDS].count() < 2).all() and len(overall) >= 2:
            st.caption("Mỗi khoảng kinh nghiệm có dữ liệu cho tối đa một vị trí, nên hiện chỉ so sánh được cột Chung.")
        for role in counts.loc[roles.index, "Chung"].sort_values(ascending=False).index:
            available = roles.loc[role, YEAR_BANDS].dropna()
            if len(available) >= 2:
                first, last = available.index[0], available.index[-1]
                st.markdown(f"**Riêng {role}**, nhóm {first} có trung vị {fmt(available.iloc[0])} triệu đồng/tháng "
                            f"({counts.at[role, first]} tin), còn nhóm {last} có trung vị "
                            f"{fmt(available.iloc[-1])} triệu đồng/tháng ({counts.at[role, last]} tin).")
                break
    with table:
        displayed = medians.apply(lambda col: col.map(lambda value: fmt(value) if pd.notna(value) else "NULL"))
        st.dataframe(displayed.rename_axis("Vị trí IT").reset_index(), hide_index=True, use_container_width=True)
        with st.expander("Số tin dùng tính từng ô"):
            st.dataframe(counts.rename_axis("Vị trí IT").reset_index(), hide_index=True, use_container_width=True)
    st.caption("Nhóm theo số năm kinh nghiệm tối thiểu nhận diện từ yêu cầu hoặc tiêu đề tin. Khoảng 1–2 gồm từ 1 đến dưới 3 năm, 3–4 gồm từ 3 đến dưới 5 năm. NULL nghĩa là ô chưa có mẫu. So sánh giữa các nhóm tin chỉ phản ánh mẫu đang xem.")


def show_salary_analysis(frame: pd.DataFrame) -> None:
    if "salary_group" not in frame:
        frame = add_salary_estimates(frame)
    st.write("So sánh lương với nguồn dữ liệu rõ ràng")
    cards = st.columns(3)
    subtitles = {"A": "Giữ mức lương nhà tuyển dụng công khai.", "B": "≈ Từ ít nhất 3 tin tương tự / 2 công ty.", "C": "NULL · Không tự gán khi thiếu căn cứ."}
    for card, group in zip(cards, GROUP_LABELS):
        with card, st.container(border=True):
            st.markdown(f'<span style="color:{COLORS[group]};font-weight:600">{GROUP_LABELS[group]}</span>', unsafe_allow_html=True)
            st.metric("Số tin", int(frame.salary_group.eq(group).sum()), label_visibility="collapsed")
            st.caption(subtitles[group])
    mode = st.radio("Dữ liệu dùng để so sánh lương", ["Công khai + ước tính", "Chỉ lương công khai"], horizontal=True, key="salary_comparison_mode")
    compare = frame.copy()
    compare["salary_min"] = compare.salary_comparison_min
    compare["salary_max"] = compare.salary_comparison_max
    if mode == "Chỉ lương công khai":
        compare.loc[compare.salary_group.ne("A"), ["salary_min", "salary_max"]] = float("nan")
    df = prepare_jobs(compare)
    st.caption("Các trường lương gốc được giữ nguyên. Ước tính B dùng lại mẫu công khai A, nên A+B không phải số quan sát lương độc lập. Nhóm C và tin chỉ có trần/sàn không dùng tính midpoint.")
    a, b = st.columns(2)
    median = df.salary_midpoint.median()
    a.metric("Trung vị midpoint · " + ("A+B" if mode.startswith("Công khai +") else "A"), f"{median/1e6:.1f} triệu/tháng" if pd.notna(median) else "NULL")
    b.metric("Tin đủ khoảng lương để so sánh", f"{df.salary_midpoint.count()} / {len(df)}")
    show_role_salary(df)
    st.subheader("Lương trung bình theo cấp bậc IT")
    levels = summary(df, "level").set_index("level")
    order = list(LEVEL_KEYWORDS)
    levels = levels.reindex(order + [level for level in levels.index if level not in order])
    levels.index = levels.index.to_series().replace("Unknown", "Chưa xác định")
    level_table = pd.DataFrame({
        "Tổng tin": levels.job_count.fillna(0).astype(int),
        "Tin dùng tính lương": levels.salary_count.fillna(0).astype(int),
        "Lương trung bình": levels.avg_salary / 1e6,
        "Lương trung vị": levels.median_salary / 1e6,
    }).rename_axis("Cấp bậc").reset_index()
    st.caption("Đơn vị: triệu đồng/tháng. Mỗi tin có đủ hai đầu khoảng lương đóng góp một giá trị bằng (lương thấp + lương cao) / 2. Cột trung bình là trung bình cộng các giá trị đó trong từng cấp bậc. Ô trống nghĩa là chưa có mẫu đủ dữ liệu.")
    st.dataframe(level_table, hide_index=True, use_container_width=True, column_config={
        name: st.column_config.NumberColumn(format="%.1f") for name in ["Lương trung bình", "Lương trung vị"]
    })
    dimension = st.selectbox("Phân nhóm lương", ["skill", "level", "city"], format_func=lambda v: {"skill": "Kỹ năng", "level": "Cấp bậc", "city": "Thành phố"}[v], key="eda_salary_dimension")
    minimum = st.number_input("Số tin có lương tối thiểu trong nhóm", 1, 100, 1, key="eda_salary_minimum")
    data = explode(df, dimension)
    included = data.loc[data.salary_midpoint.notna()].copy()
    included["Loại lương"] = included.salary_group.map(GROUP_LABELS)
    chart_data = included.groupby([dimension, "Loại lương"], as_index=False).agg(median_salary=("salary_midpoint", "median"), count=("_key", "nunique"))
    chart_data = chart_data.loc[chart_data["count"].ge(minimum)].copy()
    chart_data["million"] = chart_data.median_salary/1e6
    if chart_data.empty:
        st.info("Chưa có nhóm đủ số mẫu đã chọn. Hãy giảm ngưỡng hoặc bổ sung thêm tin có lương công khai.")
    else:
        top = chart_data.groupby(dimension).million.max().nlargest(15).index
        chart_data = chart_data.loc[chart_data[dimension].isin(top)]
        chart = alt.Chart(chart_data).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y(f"{dimension}:N", title=None, sort="-x", axis=alt.Axis(labelLimit=240)),
            yOffset=alt.YOffset("Loại lương:N"), x=alt.X("million:Q", title="Trung vị midpoint (triệu VND/tháng)"),
            color=alt.Color("Loại lương:N", scale=alt.Scale(domain=[GROUP_LABELS["A"], GROUP_LABELS["B"]], range=[COLORS["A"], COLORS["B"]]), title=None),
            tooltip=[alt.Tooltip(f"{dimension}:N", title="Nhóm"), "Loại lương:N", alt.Tooltip("million:Q", title="Triệu/tháng", format=".1f"), alt.Tooltip("count:Q", title="Số tin")])
        st.altair_chart(chart.properties(height=max(220, len(top)*52)), use_container_width=True)
    table = summary(df, dimension)
    counts = included.groupby([dimension, "salary_group"])._key.nunique().unstack(fill_value=0).reindex(columns=["A", "B"], fill_value=0).rename(columns={"A": "observed_count", "B": "estimated_count"}).reset_index()
    table = table.merge(counts, on=dimension, how="left")
    table[["observed_count", "estimated_count"]] = table[["observed_count", "estimated_count"]].fillna(0).astype(int)
    display = table.copy()
    pay_columns = {"median_salary": "Trung vị (triệu)", "avg_salary": "Trung bình (triệu)", "p25_salary": "P25 (triệu)", "p75_salary": "P75 (triệu)"}
    for column in pay_columns:
        display[column] = (display[column]/1e6).round(1)
    display = display.rename(columns={dimension: {"skill": "Kỹ năng", "level": "Cấp bậc", "city": "Thành phố"}[dimension],
        "job_count": "Tổng tin", "salary_count": "Tin có lương", "observed_count": "A · Công khai", "estimated_count": "B · Ước tính", "share_pct": "Tỷ trọng (%)", **pay_columns})
    st.dataframe(display, hide_index=True, use_container_width=True)
    st.caption("Số mẫu được hiển thị trong tooltip và bảng. Nhóm ít mẫu chỉ có giá trị tham khảo; lương B là kết quả suy từ mẫu A.")
    st.download_button("Tải bảng so sánh lương", table.to_csv(index=False).encode("utf-8-sig"), file_name=f"salary_{dimension}.csv", mime="text/csv", key="salary_summary_download")
    st.markdown("**Kiểm tra mức lương của từng tin**")
    choices = frame.index.tolist()
    selected = st.selectbox("Chọn tin để xem căn cứ lương", choices, format_func=lambda i: f"{frame.loc[i, 'title']} · {frame.loc[i, 'company']}", key="salary_inspect")
    if selected is not None:
        with st.container(border=True):
            show_salary_detail(frame.loc[selected])
    with st.expander("Phương pháp ước tính & điều kiện giữ NULL"):
        st.write("Đối chiếu trong toàn bộ dữ liệu trước khi lọc dashboard: cùng nhóm vị trí, cùng thành phố cụ thể, cùng nhóm kinh nghiệm; chênh lệch tối đa 2 năm nếu cả hai tin nêu số năm. Kỹ năng giao nhau theo Jaccard tối thiểu 0,2.")
        st.write("Chọn tối đa 7 tin gần nhất theo kỹ năng (80%) và từ trong tiêu đề (20%). Cần ít nhất 3 tin / 2 công ty, tối đa 2 tin mỗi công ty; gộp tin trùng cùng công ty/tiêu đề/địa điểm/cấp bậc. Chỉ dùng khoảng lương công khai đầy đủ, thu thập trong 180 ngày; không lấy tin đã ước tính làm mẫu.")
        st.write("Ước tính bằng trung vị từng đầu khoảng lương. Giữ NULL nếu thiếu thông tin, ít tin so sánh hoặc lương nhóm quá phân tán (IQR midpoint/trung vị > 0,6 hoặc midpoint cao nhất/thấp nhất > 3). Khoảng này mô tả nhóm đối chiếu, không phải khoảng tin cậy hay cam kết của nhà tuyển dụng.")
