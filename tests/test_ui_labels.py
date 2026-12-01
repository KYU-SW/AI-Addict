"""화면 표지 확인 (요구사항 분석서 NFR01·품질관리 계획서 T08).

중앙 화면과 방 상세 화면 모두에 '연구·교육용' 표지가 있어야 실제 임상 화면으로 오인하지 않는다.
"""

from __future__ import annotations

import re

from tests.conftest import ROOT

HTML = (ROOT / "static" / "index.html").read_text(encoding="utf-8")


def test_header_shows_research_label():
    title = re.search(r'<h1 class="brand-title">(.*?)</h1>', HTML, re.S)
    assert title and "연구·교육용" in title.group(1)


def test_detail_modal_shows_research_label():
    modal = HTML.split('id="room-detail-modal"', 1)[1].split('class="modal-body"', 1)[0]
    assert "연구·교육용" in modal and "임상 사용 불가" in modal


def test_drug_panel_says_suggestion_only():
    assert "투약 조정 제안 (규칙 기반)" in HTML
