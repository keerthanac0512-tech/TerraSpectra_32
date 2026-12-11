import { useMemo, useRef, useState } from "react";

import Map from "react-map-gl/mapbox";

import { DeckGL } from "@deck.gl/react";
import { GeoJsonLayer, ScatterplotLayer } from "@deck.gl/layers";

import { area } from "@turf/area";
import { polygon } from "@turf/helpers";

import "mapbox-gl/dist/mapbox-gl.css";

const INITIAL_VIEW_STATE = {
  longitude: 78.01,
  latitude: 17.01,
  zoom: 13,
  pitch: 0,
  bearing: 0
};


// Check whether a point is inside a polygon
function isPointInsidePolygon(point, polygonPoints) {
  const [x, y] = point;
  let inside = false;

  for (
    let i = 0, j = polygonPoints.length - 1;
    i < polygonPoints.length;
    j = i++
  ) {
    const [xi, yi] = polygonPoints[i];
    const [xj, yj] = polygonPoints[j];

    const intersects =
      yi > y !== yj > y &&
      x < ((xj - xi) * (y - yi)) / (yj - yi) + xi;

    if (intersects) inside = !inside;
  }

  return inside;
}


function FarmMap({
  farmData,
  setFarmData,
  predictionMap = null
}) {

  const mapRef = useRef(null);
  const dragRef = useRef(null);

  const [selectedFarm, setSelectedFarm] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  const ring = farmData.features[0].geometry.coordinates[0];

  const acreage = area(polygon([ring])) / 4046.8564224;

  const coordinates = ring.slice(0, -1);

  const centerLatitude =
    coordinates.reduce((sum, point) => sum + point[1], 0) /
    coordinates.length;

  const centerLongitude =
    coordinates.reduce((sum, point) => sum + point[0], 0) /
    coordinates.length;


  // Generate prediction points from the model output
  const predictionPoints = useMemo(() => {

    if (!predictionMap || predictionMap.length === 0) {
      return [];
    }

    const rows = predictionMap.length;
    const cols = predictionMap[0].length;

    const minLng = Math.min(...coordinates.map(p => p[0]));
    const maxLng = Math.max(...coordinates.map(p => p[0]));

    const minLat = Math.min(...coordinates.map(p => p[1]));
    const maxLat = Math.max(...coordinates.map(p => p[1]));

    const points = [];

    for (let row = 0; row < rows; row++) {

      for (let col = 0; col < cols; col++) {

        const lng =
          minLng + ((col + 0.5) / cols) * (maxLng - minLng);

        const lat =
          maxLat - ((row + 0.5) / rows) * (maxLat - minLat);

        if (!isPointInsidePolygon([lng, lat], coordinates)) {
          continue;
        }

        const prediction = predictionMap[row][col];

        points.push({
          position: [lng, lat],
          prediction
        });
      }
    }

    return points;

  }, [predictionMap, farmData]);


  // Create Deck.gl layers
  const layers = useMemo(() => {

    const currentRing =
      farmData.features[0].geometry.coordinates[0];

    const vertices = currentRing.slice(0, -1).map(
      (position, index) => ({
        position,
        index
      })
    );

    return [

      // Farm boundary
      new GeoJsonLayer({
        id: "farm-boundary",
        data: farmData,
        filled: true,
        stroked: true,
        getFillColor: [46, 125, 50, 20],
        getLineColor: [46, 160, 67, 255],
        getLineWidth: 3,
        lineWidthMinPixels: 2,
        pickable: true
      }),

      // Crop health prediction overlay
      new ScatterplotLayer({
        id: "crop-health-predictions",
        data: predictionPoints,
        getPosition: d => d.position,

        getRadius: 3.5,
        radiusUnits: "pixels",

        getFillColor: d =>
          d.prediction === 1
            ? [220, 40, 40, 210]
            : [30, 180, 70, 210],

        stroked: false,
        pickable: true
      }),

      // Farm editing handles
      new ScatterplotLayer({
        id: "farm-edit-handles",
        data: vertices,
        getPosition: d => d.position,
        getRadius: 7,
        radiusUnits: "pixels",
        getFillColor: [255, 255, 255, 255],
        getLineColor: [46, 160, 67, 255],
        lineWidthMinPixels: 2,
        stroked: true,
        pickable: false
      })

    ];

  }, [farmData, predictionPoints]);


  // Get mouse position
  function getMapCoordinates(event) {

    const map = mapRef.current?.getMap();

    if (!map) return null;

    const rect = event.currentTarget.getBoundingClientRect();

    return {
      map,
      pixel: [
        event.clientX - rect.left,
        event.clientY - rect.top
      ]
    };
  }


  // Start moving or resizing farm
  function handlePointerDown(event) {

    if (event.button !== 0) return;

    const result = getMapCoordinates(event);

    if (!result) return;

    const { map, pixel } = result;

    const projectedVertices = ring
      .slice(0, -1)
      .map(position => {

        const point = map.project(position);

        return [point.x, point.y];

      });

    const vertexIndex = projectedVertices.findIndex(([x, y]) => {

      const distance = Math.hypot(
        pixel[0] - x,
        pixel[1] - y
      );

      return distance < 14;

    });

    const clickedCoordinate = map.unproject(pixel);

    if (vertexIndex !== -1) {

      dragRef.current = {
        type: "vertex",
        vertexIndex,
        originalRing: ring.map(position => [...position])
      };

    } else if (
      isPointInsidePolygon(pixel, projectedVertices)
    ) {

      dragRef.current = {
        type: "polygon",
        startCoordinate: [
          clickedCoordinate.lng,
          clickedCoordinate.lat
        ],
        originalRing: ring.map(position => [...position])
      };

      setSelectedFarm(true);

    } else {
      return;
    }

    map.dragPan.disable();

    setIsDragging(true);

    event.currentTarget.setPointerCapture(event.pointerId);

    event.preventDefault();
  }


  // Update farm boundary
  function handlePointerMove(event) {

    if (!dragRef.current) return;

    const result = getMapCoordinates(event);

    if (!result) return;

    const { map, pixel } = result;

    const current = map.unproject(pixel);

    const drag = dragRef.current;

    const newRing = drag.originalRing.map(position => [
      ...position
    ]);

    if (drag.type === "vertex") {

      const index = drag.vertexIndex;

      newRing[index] = [
        current.lng,
        current.lat
      ];

      if (index === 0) {
        newRing[newRing.length - 1] = [
          current.lng,
          current.lat
        ];
      }

    }

    if (drag.type === "polygon") {

      const deltaLng =
        current.lng - drag.startCoordinate[0];

      const deltaLat =
        current.lat - drag.startCoordinate[1];

      for (let i = 0; i < newRing.length; i++) {

        newRing[i] = [
          drag.originalRing[i][0] + deltaLng,
          drag.originalRing[i][1] + deltaLat
        ];

      }

    }

    setFarmData(previous => ({
      ...previous,
      features: previous.features.map((feature, index) =>
        index === 0
          ? {
              ...feature,
              geometry: {
                ...feature.geometry,
                coordinates: [newRing]
              }
            }
          : feature
      )
    }));
  }


  // Finish dragging
  function handlePointerUp(event) {

    if (!dragRef.current) return;

    const map = mapRef.current?.getMap();

    if (map) {
      map.dragPan.enable();
    }

    dragRef.current = null;

    setIsDragging(false);

    if (
      event.currentTarget.hasPointerCapture(event.pointerId)
    ) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  }


  return (

    <div
      style={{
        position: "relative",
        width: "100%",
        height: "100%",
        overflow: "hidden",
        cursor: isDragging ? "grabbing" : "default"
      }}

      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerUp}
    >

      <DeckGL
        initialViewState={INITIAL_VIEW_STATE}
        controller={!isDragging}
        layers={layers}
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: "100%",
          height: "100%"
        }}
      >

        <Map
          ref={mapRef}
          mapboxAccessToken={import.meta.env.VITE_MAPBOX_TOKEN}
          mapStyle="mapbox://styles/mapbox/streets-v12"
          dragPan={!isDragging}
          style={{
            width: "100%",
            height: "100%"
          }}
        />

      </DeckGL>


      {/* Prediction legend */}
      <div
        style={{
          position: "absolute",
          top: "15px",
          right: "15px",
          zIndex: 10,
          background: "white",
          padding: "12px",
          borderRadius: "8px",
          fontSize: "12px",
          boxShadow: "0 2px 8px rgba(0,0,0,0.15)"
        }}
      >

        <strong>Crop Health Legend</strong>

        <p style={{ margin: "8px 0" }}>
          <span style={{
            display: "inline-block",
            width: "11px",
            height: "11px",
            borderRadius: "50%",
            background: "rgb(30,180,70)",
            marginRight: "7px"
          }}></span>
          Healthy
        </p>

        <p style={{ margin: 0 }}>
          <span style={{
            display: "inline-block",
            width: "11px",
            height: "11px",
            borderRadius: "50%",
            background: "rgb(220,40,40)",
            marginRight: "7px"
          }}></span>
          Stressed
        </p>

        <small>
          {predictionPoints.length > 0
            ? `${predictionPoints.length} prediction points`
            : "Run tiled prediction to display results"}
        </small>

      </div>


      {/* Editing instructions */}
      <div
        style={{
          position: "absolute",
          left: "15px",
          bottom: "15px",
          zIndex: 10,
          background: "white",
          padding: "10px 14px",
          borderRadius: "8px",
          fontSize: "12px",
          boxShadow: "0 2px 8px rgba(0,0,0,0.15)"
        }}
      >
        <strong>Farm Editing</strong>
        <p>Drag inside the green area to move it.</p>
        <p>Drag a white corner to reshape it.</p>
      </div>


      {/* Farm information */}
      {selectedFarm && (

        <div
          style={{
            position: "absolute",
            top: "15px",
            left: "15px",
            zIndex: 10,
            background: "white",
            padding: "18px",
            borderRadius: "10px",
            width: "230px",
            boxShadow: "0 3px 12px rgba(0,0,0,0.2)"
          }}
        >

          <button
            onClick={() => setSelectedFarm(false)}
            style={{
              float: "right",
              border: "none",
              background: "transparent",
              cursor: "pointer",
              fontSize: "18px"
            }}
          >
            ×
          </button>

          <h3>Farm Information</h3>

          <p>
            <strong>Name:</strong>{" "}
            {farmData.features[0].properties.name}
          </p>

          <p>
            <strong>Area:</strong>{" "}
            {acreage.toFixed(2)} Acres
          </p>

          <p>
            <strong>Latitude:</strong>{" "}
            {centerLatitude.toFixed(6)}
          </p>

          <p>
            <strong>Longitude:</strong>{" "}
            {centerLongitude.toFixed(6)}
          </p>

          <p>
            <strong>Status:</strong>{" "}
            {farmData.features[0].properties.status}
          </p>

        </div>

      )}

    </div>

  );

}

export default FarmMap;