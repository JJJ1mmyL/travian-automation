from travian.functions import adventure, buildings, farm_list, tasks, village_overview, village_summary

FUNCTIONS = {
    village_summary.name: village_summary,
    village_overview.name: village_overview,
    buildings.name: buildings,
    farm_list.name: farm_list,
    adventure.name: adventure,
    tasks.name: tasks,
}
