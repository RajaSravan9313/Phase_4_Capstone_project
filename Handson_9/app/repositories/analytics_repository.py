from sqlalchemy import and_, case, desc, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import DeviceAnalytics


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_device_analytics(self) -> DeviceAnalytics:
        totals = self._session.execute(
            select(
                func.count(DeviceRow.device_id).label("total_devices"),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
                ).label("online_devices"),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ).label("offline_devices"),
            )
        ).one()

        by_type = self._session.execute(
            select(
                DeviceRow.device_type.label("device_type"),
                func.count(DeviceRow.device_id).label("total_devices"),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
                ).label("online_count"),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ).label("offline_count"),
            )
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()

        attention_devices = self._session.execute(
            select(func.count()).select_from(
                select(DeviceRow.device_id)
                .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
                .group_by(DeviceRow.device_id, DeviceRow.status)
                .having(
                    or_(DeviceRow.status == "offline", func.count(AlertRow.id) > 0)
                )
                .subquery()
            )
        ).scalar_one()

        total_alerts = self._session.scalar(select(func.count(AlertRow.id))) or 0
        alerts_on_offline_devices = self._session.scalar(
            select(func.count(AlertRow.id))
            .select_from(AlertRow)
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(
                and_(
                    DeviceRow.status == "offline",
                    AlertRow.message != "",
                )
            )
        ) or 0

        alerts_per_device = self._session.execute(
            select(
                DeviceRow.device_id.label("device_id"),
                DeviceRow.name.label("device_name"),
                DeviceRow.device_type.label("device_type"),
                DeviceRow.status.label("status"),
                func.count(AlertRow.id).label("alert_count"),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
            )
            .order_by(DeviceRow.name, DeviceRow.device_id)
        ).all()

        repeated_alert_devices = self._session.execute(
            select(
                DeviceRow.device_id.label("device_id"),
                DeviceRow.name.label("device_name"),
                DeviceRow.device_type.label("device_type"),
                DeviceRow.status.label("status"),
                func.count(AlertRow.id).label("alert_count"),
            )
            .select_from(DeviceRow)
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
            )
            .having(func.count(AlertRow.id) > 1)
            .order_by(desc("alert_count"), DeviceRow.name)
        ).all()

        ranked_alerts = (
            select(
                AlertRow.id.label("id"),
                AlertRow.device_id.label("device_id"),
                DeviceRow.name.label("device_name"),
                AlertRow.message.label("message"),
                AlertRow.timestamp.label("timestamp"),
                func.row_number()
                .over(
                    partition_by=AlertRow.device_id,
                    order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
                )
                .label("alert_rank"),
            )
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .subquery()
        )
        latest_alerts = self._session.execute(
            select(
                ranked_alerts.c.id,
                ranked_alerts.c.device_id,
                ranked_alerts.c.device_name,
                ranked_alerts.c.message,
                ranked_alerts.c.timestamp,
            )
            .where(ranked_alerts.c.alert_rank == 1)
            .order_by(ranked_alerts.c.timestamp.desc(), ranked_alerts.c.id.desc())
            .limit(10)
        ).all()

        return DeviceAnalytics(
            total_devices=totals.total_devices,
            online_devices=totals.online_devices,
            offline_devices=totals.offline_devices,
            devices_needing_attention=attention_devices,
            devices_by_type=[dict(row._mapping) for row in by_type],
            total_alerts=total_alerts,
            alerts_on_offline_devices=alerts_on_offline_devices,
            alerts_per_device=[dict(row._mapping) for row in alerts_per_device],
            repeated_alert_devices=[dict(row._mapping) for row in repeated_alert_devices],
            latest_alerts=[dict(row._mapping) for row in latest_alerts],
        )