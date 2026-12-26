import { FlowBoard } from "../../../components/flow-board";
import { ScreenerView } from "../../../components/screener-view";
import { DividendDeposit } from "../../../components/dividend-deposit";
import { StockGroups } from "../../../components/stock-groups";
import { WatchQuadrant } from "../../../components/watch-quadrant";
import { WatchlistView } from "../../../components/watchlist-view";

export default function WatchlistPage() {
  return (
    <>
      <div className="pagehead"><h1>Các mã đang theo dõi</h1><p className="muted">Giá đóng cửa gần nhất và mức thay đổi, cập nhật theo lịch chạy.</p></div>
      <ScreenerView />
      <FlowBoard />
      <WatchlistView />
      <StockGroups />
      <DividendDeposit />
      <WatchQuadrant />
    </>
  );
}
