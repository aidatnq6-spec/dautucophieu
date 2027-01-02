import { ALL, type TabSet } from "./page-tabs";

/** The tabs of Vĩ mô (spec docs/superpowers/specs/2026-12-27-tab-danh-muc-vi-mo-design.md). */
export const MACRO_TABS = {
  tabs: [["tong-quan", "Tổng quan"], ["lai-suat", "Lãi suất & tiền tệ"], ["ty-gia", "Tỷ giá & vàng"], ["viet-nam", "Kinh tế Việt Nam"],
    ["the-gioi", "Thế giới"], ["tac-dong", "Chu kỳ & tác động"], ["lich", "Lịch & nhật ký"], [ALL, "Tất cả"]],
  blocks: {
    "tong-quan": ["summary", "signals", "risk-book", "indicators"],
    "lai-suat": ["rate-cycle", "rate-rises", "transmission", "corridor", "omo"],
    "ty-gia": ["fx-pressure", "central-rate", "rate-spread", "fx-balance", "gold-prices", "sjc-gap"],
    "viet-nam": ["gdp", "cpi", "customs", "fiscal"],
    "the-gioi": ["war", "us-chain", "us-markets", "asia", "fed-path"],
    "tac-dong": ["indicator-groups", "clock", "shocks", "chain", "impact", "sensitivity", "phase"],
    "lich": ["us-calendar", "calendar"],
  },
  sections: { "so-rui-ro": "tong-quan", "lich-vi-mo": "lich", "truyen-dan-tien-te": "lai-suat", "hanh-lang-lai-suat": "lai-suat", "ap-luc-ty-gia": "ty-gia",
    "tai-khoa-chinh-sach": "viet-nam", "gdp-viet-nam": "viet-nam", "bon-cu-soc": "tac-dong", "chien-su": "the-gioi" },
} as const satisfies TabSet;
