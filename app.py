import streamlit as st
from pypdf import PdfReader, PdfWriter
import copy
import io

# 페이지 기본 설정
st.set_page_config(
    page_title="A3 PDF 분할 서비스 (선택적 분할)",
    page_icon="✂️",
    layout="centered"
)

def parse_page_numbers(page_str):
    """
    사용자가 입력한 "1, 3, 5" 같은 문자열을 파싱하여 정수 집합(set)으로 반환
    """
    pages = set()
    if not page_str:
        return pages
    
    parts = page_str.split(',')
    for part in parts:
        part = part.strip()
        if part.isdigit():
            pages.add(int(part))
    return pages

def split_pdf(input_file, double_side_pages):
    """
    input_file: 업로드된 PDF
    double_side_pages: 양쪽(좌+우)을 모두 저장할 페이지 번호들이 담긴 set
    """
    reader = PdfReader(input_file)
    writer = PdfWriter()
    
    total_pages = len(reader.pages)
    
    # 진행률 표시바 생성
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, page in enumerate(reader.pages):
        current_page_num = i + 1  # 1부터 시작하는 페이지 번호
        
        # 현재 페이지의 크기 정보
        width = page.mediabox.width
        height = page.mediabox.height
        
        # 1. 왼쪽 페이지 생성 (모든 페이지에 대해 항상 저장)
        left_page = copy.copy(page)
        left_page.mediabox.upper_right = (width / 2, height)
        writer.add_page(left_page)
        
        # 2. 오른쪽 페이지 생성 (지정된 페이지 번호인 경우에만 저장)
        if current_page_num in double_side_pages:
            right_page = copy.copy(page)
            right_page.mediabox.lower_left = (width / 2, 0)
            writer.add_page(right_page)
            
            log_msg = f"페이지 {current_page_num}: 좌+우 저장됨"
        else:
            log_msg = f"페이지 {current_page_num}: 좌측만 저장됨"
        
        # 진행률 업데이트
        progress = (i + 1) / total_pages
        progress_bar.progress(progress)
        status_text.text(f"처리 중... {i + 1}/{total_pages} ({log_msg})")

    # 처리가 끝난 데이터를 메모리 버퍼에 저장
    output_buffer = io.BytesIO()
    writer.write(output_buffer)
    output_buffer.seek(0)
    
    # UI 정리
    progress_bar.empty()
    status_text.empty()
    
    return output_buffer

# --- 메인 UI 영역 ---
st.title("✂️ A3 PDF 스마트 분할기")
st.markdown("""
기본적으로 **A3의 왼쪽 절반(1페이지)**만 저장합니다.  
오른쪽 내용도 필요한 **특정 페이지**가 있다면 번호를 입력해주세요.
""")

st.divider()

# 파일 업로더
uploaded_file = st.file_uploader("PDF 파일을 드래그하거나 선택하세요", type=["pdf"])

if uploaded_file is not None:
    # 1. 파일 정보 표시
    reader_preview = PdfReader(uploaded_file)
    total_count = len(reader_preview.pages)
    st.info(f"파일명: {uploaded_file.name} (총 {total_count} 페이지)")

    # 2. 사용자 입력: 양쪽 다 저장할 페이지 번호
    st.write("🔽 **설정 옵션**")
    user_input = st.text_input(
        label="두 쪽(좌+우) 모두 저장할 페이지 번호 (쉼표로 구분)",
        placeholder="예: 1, 3, 5 (비워두면 모든 페이지의 왼쪽만 저장됩니다)",
        help="여기에 적힌 페이지는 A4 두 장으로 나뉘고, 적히지 않은 페이지는 왼쪽 한 장만 저장됩니다."
    )

    # 3. 변환 버튼
    if st.button("설정대로 변환하기", type="primary"):
        target_pages = parse_page_numbers(user_input)
        
        with st.spinner("PDF를 처리하는 중입니다..."):
            try:
                processed_pdf = split_pdf(uploaded_file, target_pages)
                
                st.success("완료되었습니다!")
                
                st.download_button(
                    label="📥 결과 PDF 다운로드",
                    data=processed_pdf,
                    file_name=f"smart_split_{uploaded_file.name}",
                    mime="application/pdf"
                )
                
            except Exception as e:
                st.error(f"오류가 발생했습니다: {e}")