from travian.functions import (
    adventure,
    buildings,
    farm_list,
    incoming_alert,
    storage_alert,
    tasks,
    village_summary,
)

FUNCTIONS = {
    village_summary.name: village_summary,
    incoming_alert.name: incoming_alert,
    storage_alert.name: storage_alert,
    buildings.name: buildings,
    farm_list.name: farm_list,
    adventure.name: adventure,
    tasks.name: tasks,
}
