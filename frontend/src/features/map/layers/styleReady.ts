import type { Map } from "maplibre-gl";

/** Whether the map has a loaded style to add sources and layers to. It has none after a
 * hot reload removed it, and none while a theme change swaps the style: ``getStyle`` is
 * empty until the new one loads, and "style.load" fires then. (Its type promises a style
 * always.) */
export const styleReady = (map: Map) => (map.getStyle() as object | undefined) !== undefined;
