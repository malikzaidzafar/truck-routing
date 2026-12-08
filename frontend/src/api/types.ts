/** The API's shapes, generated from its OpenAPI schema (npm run gen:api). */
import type { components } from "./schema";

type Schemas = components["schemas"];
export type Health = Schemas["Health"];
export type Place = Schemas["Place"];
export type PrepareRequest = Schemas["PrepareRequest"];
export type PrepareResponse = Schemas["PrepareResponse"];
export type WeatherRequest = Schemas["WeatherRequest"];
export type Plan = Schemas["Plan"];
export type Route = Schemas["Route"];
export type Checkpoint = Schemas["Checkpoint"];
export type Stop = Schemas["Stop"];
export type ScheduleSummary = Schemas["ScheduleSummary"];
export type Comparison = Schemas["Comparison"];
export type MilesByLevel = Schemas["MilesByLevel"];
export type Heatmap = Schemas["Heatmap"];
export type HeatmapReady = Schemas["HeatmapReadyResponse"];
export type Scenario = Schemas["Scenario"];
