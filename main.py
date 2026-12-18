import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    confusion_matrix, roc_auc_score, average_precision_score,
    roc_curve, recall_score, precision_score, f1_score, accuracy_score
)

# 1. 페이지 기본 설정
st.set_page_config(
    page_title="유방암 악성 종양 예측 대시보드",
    page_icon="🩺",
    layout="wide"
)

SELECTED_FEATURES = [
    'worst radius',
    'worst concave points',
    'worst texture',
    'worst smoothness',
    'worst symmetry',
    'radius error',
    'texture error'
]

FEATURE_LABELS = {
    'worst radius': '최대 반지름 (worst radius)',
    'worst concave points': '최대 오목 점 수 (worst concave points)',
    'worst texture': '최대 표면 질감 (worst texture)',
    'worst smoothness': '최대 매끄러움 (worst smoothness)',
    'worst symmetry': '최대 대칭성 (worst symmetry)',
    'radius error': '반지름 표준오차 (radius error)',
    'texture error': '표면 질감 표준오차 (texture error)'
}

# 2. 데이터 로드 및 모델 학습 (캐싱으로 빠른 재실행)
from sklearn.datasets import load_breast_cancer

@st.cache_resource
def load_and_train():
    data = load_breast_cancer(as_frame=True)
    df = data.frame.copy()
    df['target_name'] = df['target'].map({0: 'malignant', 1: 'benign'})

    X = df[SELECTED_FEATURES]
    y = (df['target'] == 0).astype(int)  # 1 = 악성(malignant), 0 = 양성(benign)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, stratify=y, random_state=42
    )

    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', LogisticRegression(max_iter=5000, random_state=42))
    ])
    pipeline.fit(X_train, y_train)

    y_prob = pipeline.predict_proba(X_test)[:, 1]
    return df, X_train, X_test, y_train, y_test, pipeline, y_prob

    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', LogisticRegression(max_iter=5000, random_state=42))
    ])
    pipeline.fit(X_train, y_train)

    y_prob = pipeline.predict_proba(X_test)[:, 1]
    return df, X_train, X_test, y_train, y_test, pipeline, y_prob

df, X_train, X_test, y_train, y_test, pipeline, y_prob = load_and_train()

# 3. 사이드바: 환자 세포핵 수치 입력 & 임계값 설정
st.sidebar.header("🔬 세포핵 측정값 입력")
st.sidebar.caption("슬라이더를 조절해 실시간 악성 확률을 예측해 보세요.")

# 프리셋 버튼 (실제 테스트 데이터의 악성/양성 대표 샘플 불러오기)
preset = st.sidebar.radio(
    "샘플 프리셋 선택",
    ["직접 조절 (중앙값 기본)", "실제 양성(Benign) 사례", "실제 악성(Malignant) 사례"]
)

if preset == "실제 양성(Benign) 사례":
    default_vals = df[df['target'] == 1][SELECTED_FEATURES].median()
elif preset == "실제 악성(Malignant) 사례":
    default_vals = df[df['target'] == 0][SELECTED_FEATURES].median()
else:
    default_vals = df[SELECTED_FEATURES].median()

user_input = {}
for feat in SELECTED_FEATURES:
    min_val = float(df[feat].min())
    max_val = float(df[feat].max())
    val = float(default_vals[feat])
    step = (max_val - min_val) / 200.0
    user_input[feat] = st.sidebar.slider(
        FEATURE_LABELS[feat],
        min_value=round(min_val, 4),
        max_value=round(max_val, 4),
        value=round(val, 4),
        step=round(step, 5)
    )

st.sidebar.divider()
threshold = st.sidebar.slider(
    "분류 임계값 (Threshold)",
    min_value=0.10,
    max_value=0.90,
    value=0.35,
    step=0.05,
    help="암 환자를 놓치지 않기 위해 기본값(0.50)보다 낮춘 0.35를 권장합니다."
)

# 4. 메인 화면 타이틀
st.title("🩺 유방암 악성 종양 예측 웹앱")
st.markdown(
    "위스콘신 유방암 데이터셋(WDBC)에서 다중공선성을 제거한 **핵심 7개 속성**과 "
    "**로지스틱 회귀(7:3 계층적 분할)** 모델을 활용한 실시간 예측 및 분석 대시보드입니다."
)

# 실시간 예측 수행
input_df = pd.DataFrame([user_input])
pred_prob = pipeline.predict_proba(input_df)[0, 1]
is_malignant = pred_prob >= threshold

# 상단 예측 결과 배너 및 지표
col_pred1, col_pred2, col_pred3 = st.columns([1.3, 1, 1])

with col_pred1:
    if is_malignant:
        st.error(f"### ⚠️ 예측 결과: 악성 의심 (Malignant)")
    else:
        st.success(f"### ✅ 예측 결과: 양성 추정 (Benign)")

with col_pred2:
    st.metric(
        label="악성(암) 예측 확률",
        value=f"{pred_prob * 100:.2f}%",
        delta=f"임계값 {threshold * 100:.0f}% 대비 {(pred_prob - threshold) * 100:+.2f}%p",
        delta_color="inverse"
    )

with col_pred3:
    y_pred_test = (y_prob >= threshold).astype(int)
    st.metric(
        label=f"테스트 악성 재현율 (Th={threshold:.2f})",
        value=f"{recall_score(y_test, y_pred_test) * 100:.2f}%",
        delta=f"ROC-AUC {roc_auc_score(y_test, y_prob):.4f}"
    )

st.divider()

# 5. 탭 구성: 모델 평가 / 피처 영향력 / 데이터 탐색
tab1, tab2, tab3 = st.tabs(["📊 모델 성능 평가 (7:3 Test)", "⚖️ 핵심 7개 속성 가중치", "🗂️ 데이터셋 요약"])

with tab1:
    y_pred_test = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred_test).ravel()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("정확도 (Accuracy)", f"{accuracy_score(y_test, y_pred_test):.4f}")
    m2.metric("악성 재현율 (Recall)", f"{recall_score(y_test, y_pred_test):.4f}")
    m3.metric("악성 정밀도 (Precision)", f"{precision_score(y_test, y_pred_test):.4f}")
    m4.metric("F1-Score", f"{f1_score(y_test, y_pred_test):.4f}")

    fig_col1, fig_col2 = st.columns(2)

    with fig_col1:
        fig1, ax1 = plt.subplots(figsize=(5.5, 4.2))
        cm = confusion_matrix(y_test, y_pred_test)
        sns.heatmap(
            cm, annot=True, fmt='d', cmap='Blues', cbar=False, ax=ax1,
            xticklabels=['Pred: Benign (0)', 'Pred: Malignant (1)'],
            yticklabels=['Actual: Benign (0)', 'Actual: Malignant (1)'],
            annot_kws={'size': 13, 'weight': 'bold'}
        )
        ax1.set_title(f'Confusion Matrix (Threshold = {threshold:.2f})')
        st.pyplot(fig1)

    with fig_col2:
        fig2, ax2 = plt.subplots(figsize=(5.5, 4.2))
        fpr, tpr, _ = roc_curve(y_test, y_prob)
        roc_auc = roc_auc_score(y_test, y_prob)
        ax2.plot(fpr, tpr, color='#d9534f', lw=2.5, label=f'Logistic Regression (AUC = {roc_auc:.4f})')
        ax2.plot([0, 1], [0, 1], color='gray', linestyle='--', lw=1)
        ax2.scatter(fp / (fp + tn), tp / (tp + fn), color='black', zorder=5, label=f'Threshold = {threshold:.2f}')
        ax2.set_xlabel('False Positive Rate (1 - Specificity)')
        ax2.set_ylabel('True Positive Rate (Recall)')
        ax2.set_title('ROC Curve (Test Set: 171 Samples)')
        ax2.legend(loc='lower right')
        ax2.grid(alpha=0.3)
        st.pyplot(fig2)

    st.info(
        f"**판별 상세 (테스트 171건 기준):** 실제 악성 64건 중 **{tp}건 정탐(TP)**, "
        f"**{fn}건 놓침(FN)** / 실제 양성 107건 중 **{tn}건 정상 판정(TN)**, **{fp}건 오진(FP)**"
    )

with tab2:
    clf = pipeline.named_steps['clf']
    coef_df = pd.DataFrame({
        '속성명 (Feature)': SELECTED_FEATURES,
        '설명': [FEATURE_LABELS[f] for f in SELECTED_FEATURES],
        '표준화 회귀 계수 (w)': clf.coef_[0],
        '오즈비 (Odds Ratio)': np.exp(clf.coef_[0])
    }).sort_values('표준화 회귀 계수 (w)', ascending=False)

    st.dataframe(coef_df.round(4), use_container_width=True, hide_index=True)

    fig3, ax3 = plt.subplots(figsize=(8, 3.8))
    coef_sorted = coef_df.sort_values('표준화 회귀 계수 (w)', ascending=True)
    colors = ['#2b5c8f' if c >= 0 else '#d9534f' for c in coef_sorted['표준화 회귀 계수 (w)']]
    ax3.barh(coef_sorted['속성명 (Feature)'], coef_sorted['표준화 회귀 계수 (w)'], color=colors)
    ax3.axvline(0, color='black', lw=0.8)
    ax3.set_xlabel('Standardized Coefficient (w)')
    ax3.set_title('Feature Weights (Log-Odds Impact)')
    ax3.grid(axis='x', alpha=0.3)
    st.pyplot(fig3)

with tab3:
    st.markdown("""
    - **전체 샘플 수:** 569건 (양성 `benign`: 357건 [62.74%], 악성 `malignant`: 212건 [37.26%])
    - **전처리 파이프라인:** `target_name` 제거 → `StandardScaler` 표준화 → 다중공선성(VIF) 제거를 위해 핵심 7개 속성 선택
    - **검증 방식:** 계층적 7:3 분할 (학습 398건 / 테스트 171건)
    """)
    st.dataframe(df[SELECTED_FEATURES + ['target_name']].head(15), use_container_width=True)

st.caption("※ 본 웹앱은 데이터 분석 학습 및 연구 목적의 예측 모델 데모이며, 실제 의학적 진단을 대체할 수 없습니다.")
