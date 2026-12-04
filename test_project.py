import csv

import pytest
import config
import main
from main import 정제


@pytest.fixture
def 설정():
    return config.설정()


def test_정상_행은_그대로_남는다(설정):
    행들 = [
        {
            설정["날짜열"]: "2026-04-01",
            설정["분류열"]: "수학",
            설정["수치열"]: "60",
        }
    ]
    남김, 버림 = 정제(행들, 설정)
    assert len(남김) == 1
    assert 남김[0][0] == "2026-04-01"
    assert 남김[0][2] == 60
    assert sum(버림.values()) == 0


def test_수치가_비어_있는_행은_버린다(설정):
    행들 = [
        {
            설정["날짜열"]: "2026-04-01",
            설정["분류열"]: "영어",
            설정["수치열"]: "",
        }
    ]
    남김, 버림 = 정제(행들, 설정)
    assert 남김 == []
    assert 버림["수치가 비어 있음"] == 1


def test_숫자가_아닌_행은_버린다(설정):
    행들 = [
        {
            설정["날짜열"]: "2026-04-01",
            설정["분류열"]: "물리",
            설정["수치열"]: "abc",
        }
    ]
    남김, 버림 = 정제(행들, 설정)
    assert 남김 == []
    assert 버림["숫자가 아님"] == 1


@pytest.mark.parametrize(
    "시간값, 기대_남김수",
    [
        ("-1", 0),
        ("0", 1),
        ("600", 1),
        ("601", 0),
    ],
)
def test_최댓값_경계값_600을_지킨다(설정, 시간값, 기대_남김수):
    행들 = [
        {
            설정["날짜열"]: "2026-04-01",
            설정["분류열"]: "프로그래밍",
            설정["수치열"]: 시간값,
        }
    ]
    남김, _ = 정제(행들, 설정)
    assert len(남김) == 기대_남김수


def test_분류_공백과_영문_표기를_하나로_정규화한다(설정):
    행들 = [
        {
            설정["날짜열"]: "2026-04-01",
            설정["분류열"]: "수학",
            설정["수치열"]: "30",
        },
        {
            설정["날짜열"]: "2026-04-02",
            설정["분류열"]: "수학 ",
            설정["수치열"]: "40",
        },
        {
            설정["날짜열"]: "2026-04-03",
            설정["분류열"]: "Math",
            설정["수치열"]: "50",
        },
    ]
    남김, _ = 정제(행들, 설정)
    assert {항목[1] for 항목 in 남김} == {"수학"}
    assert sum(항목[2] for 항목 in 남김) == 120


@pytest.fixture
def 분석_환경(monkeypatch, tmp_path):
    설정값 = {
        "이름": "테스트",
        "파일": "input.csv",
        "날짜열": "날짜",
        "분류열": "과목",
        "수치열": "시간",
        "단위": "분",
        "최댓값": 600,
    }
    행들 = [
        {"날짜": "2026-04-01", "과목": "English", "시간": "30"},
        {"날짜": "2026-04-02", "과목": "영어", "시간": "50"},
        {"날짜": "2026-04-03", "과목": "수학", "시간": "20"},
    ]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(main.config, "설정", lambda: 설정값)
    monkeypatch.setattr(main, "읽기", lambda 경로: 행들)
    return tmp_path


def test_명령줄_분류로_해당_요약만_출력한다(분석_환경, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["main.py", "영어"])

    main.main()

    출력 = capsys.readouterr().out
    assert "[분류별 합계]" in 출력
    assert "영어" in 출력
    assert "수학" not in 출력
    assert "80" in 출력
    with open("output.csv", encoding="utf-8-sig", newline="") as f:
        assert list(csv.DictReader(f)) == [
            {"분류": "영어", "합계": "80", "건수": "2", "최댓값": "50"},
        ]


def test_없는_분류는_안내하고_빈_요약을_내보낸다(
    분석_환경, monkeypatch, capsys
):
    monkeypatch.setattr("sys.argv", ["main.py", "미술"])

    main.main()

    출력 = capsys.readouterr().out
    assert "분류 '미술'에 해당하는 데이터가 없습니다." in 출력
    assert "[분류별 합계]" not in 출력
    with open("output.csv", encoding="utf-8-sig", newline="") as f:
        assert list(csv.reader(f)) == [["분류", "합계", "건수", "최댓값"]]


def test_전체_요약을_output_csv로_저장한다(분석_환경, monkeypatch):
    monkeypatch.setattr("sys.argv", ["main.py"])

    main.main()

    assert (분석_환경 / "output.csv").read_bytes().startswith(b"\xef\xbb\xbf")
    with open("output.csv", encoding="utf-8-sig", newline="") as f:
        assert list(csv.DictReader(f)) == [
            {"분류": "수학", "합계": "20", "건수": "1", "최댓값": "20"},
            {"분류": "영어", "합계": "80", "건수": "2", "최댓값": "50"},
        ]