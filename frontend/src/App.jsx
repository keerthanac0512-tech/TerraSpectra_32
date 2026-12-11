import { useState, useEffect, useMemo } from "react";

import FarmMap from "./components/FarmMap";
import { farmGeoJSON } from "./data/mockFarmData";

import { area } from "@turf/area";
import { polygon } from "@turf/helpers";

import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {

  const [farmData, setFarmData] = useState(() =>
    JSON.parse(JSON.stringify(farmGeoJSON))
  );

  const [analytics, setAnalytics] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [selectedSnapshot, setSelectedSnapshot] = useState(0);

  const [apiStatus, setApiStatus] = useState("Connecting...");

  const [prediction, setPrediction] = useState(null);
  const [tileResult, setTileResult] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [showPrediction, setShowPrediction] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");

  // FARM CALCULATIONS

  const ring = farmData.features[0].geometry.coordinates[0];

  const farmArea = area(polygon([ring])) / 4046.8564224;

  // BACKEND DATA

  useEffect(() => {

    async function loadDashboardData() {

      try {

        const healthResponse = await fetch(`${API_URL}/health`);

        if (!healthResponse.ok) {
          throw new Error("Backend is not responding.");
        }

        const healthData = await healthResponse.json();

        setApiStatus(
          healthData.model_loaded ? "Connected" : "Model not loaded"
        );

        const [analyticsResponse, timelineResponse] =
          await Promise.all([
            fetch(`${API_URL}/analytics`),
            fetch(`${API_URL}/timeline`)
          ]);

        if (!analyticsResponse.ok || !timelineResponse.ok) {
          throw new Error("Unable to load dashboard data.");
        }

        const analyticsData = await analyticsResponse.json();
        const timelineData = await timelineResponse.json();

        setAnalytics(analyticsData);
        setTimeline(timelineData.snapshots || []);

      } catch (err) {

        setApiStatus("Disconnected");
        setError(err.message);

      }

    }

    loadDashboardData();

  }, []);

  // RESET FARM

  function resetFarm() {
    setFarmData(JSON.parse(JSON.stringify(farmGeoJSON)));
  }

  // SAMPLE PREDICTION

  async function runPrediction() {

    setLoading(true);
    setError("");
    setPrediction(null);

    try {

      const response = await fetch(`${API_URL}/predict`, {
        method: "POST"
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Prediction failed.");
      }

      setPrediction(result);

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }

  }

  // TILED PREDICTION

  async function runTilePrediction() {

    setLoading(true);
    setError("");

    try {

      const response = await fetch(`${API_URL}/tile-predict`, {
        method: "POST"
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Tiled prediction failed.");
      }

      setTileResult(result);

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }

  }

  // ANALYTICS

  const farmAnalytics = analytics?.farm_analytics;
  const spectralAnalytics = analytics?.spectral_analytics;

  const currentSnapshot = timeline[selectedSnapshot];

  const totalAcres =
    farmAnalytics?.total_farm_acres ?? farmArea;

  const healthyAcres =
    farmAnalytics?.healthy_acres ?? 0;

  const stressedAcres =
    farmAnalytics?.acreage_at_risk ?? 0;

  const healthyPercentage =
    farmAnalytics?.healthy_percentage ?? 0;

  const stressedPercentage =
    farmAnalytics?.stressed_percentage ?? 0;

  // SPECTRAL CHART

  const anomalyChartData = useMemo(() => {

    if (!spectralAnalytics) return [];

    const percentages = spectralAnalytics.outlier_percentages || {};

    return (spectralAnalytics.anomalous_bands || []).map(band => ({
      band,
      percentage: percentages[String(band)] || 0
    }));

  }, [spectralAnalytics]);

  const topAnomalies = [...anomalyChartData]
    .sort((a, b) => b.percentage - a.percentage)
    .slice(0, 15);

  // TIMELINE

  const timelinePoints = timeline.map((item, index) => {

    const x = 40 + index * 110;
    const y = 180 - item.healthy_percentage * 1.5;

    return `${x},${y}`;

  }).join(" ");

  return (

    <div className="app">

      {/* HEADER */}

      <header className="header">

        <div>
          <h1>TerraSpectra</h1>
          <p>Hyperspectral Crop Disease Forecasting</p>
        </div>

        <div className="status">

          <span className={`status-dot ${
            apiStatus === "Connected" ? "online" : ""
          }`} />

          {apiStatus}

        </div>

      </header>

      <main className="dashboard">

        {/* NAVIGATION */}

        <nav className="dashboard-nav">

          <button
            className={activeTab === "overview" ? "active" : ""}
            onClick={() => setActiveTab("overview")}
          >
            Overview
          </button>

          <button
            className={activeTab === "analytics" ? "active" : ""}
            onClick={() => setActiveTab("analytics")}
          >
            Spectral Analytics
          </button>

          <button
            className={activeTab === "prediction" ? "active" : ""}
            onClick={() => setActiveTab("prediction")}
          >
            Crop Prediction
          </button>

        </nav>

        {/* OVERVIEW */}

        {activeTab === "overview" && (

          <>

            <section className="welcome">

              <div>
                <h2>Farm Monitoring Dashboard</h2>

                <p>
                  Monitor agricultural fields, analyze hyperspectral
                  data and visualize crop health.
                </p>
              </div>

              <span className="demo-badge">
                AGRICULTURAL INTELLIGENCE PLATFORM
              </span>

            </section>

            {/* STATISTICS */}

            <section className="stats">

              <div className="stat-card">
                <span className="stat-icon">🌾</span>
                <h3>Total Farm Area</h3>
                <p>{totalAcres.toFixed(2)}</p>
                <small>Acres</small>
              </div>

              <div className="stat-card healthy-card">
                <span className="stat-icon">🌱</span>
                <h3>Healthy Area</h3>
                <p>{healthyAcres.toFixed(2)}</p>
                <small>Acres</small>
              </div>

              <div className="stat-card risk-card">
                <span className="stat-icon">⚠️</span>
                <h3>Area at Risk</h3>
                <p>{stressedAcres.toFixed(2)}</p>
                <small>Acres</small>
              </div>

              <div className="stat-card">
                <span className="stat-icon">🛰️</span>
                <h3>Spectral Bands</h3>
                <p>{spectralAnalytics?.total_spectral_bands ?? 220}</p>
                <small>Hyperspectral bands</small>
              </div>

            </section>

            {/* MAP */}

            <section className="visual-card">

              <div className="section-heading">

                <div>
                  <h2>Geospatial Farm Monitoring</h2>
                  <p>Interactive Mapbox crop health visualization</p>
                </div>

                <button onClick={resetFarm}>
                  Reset Boundary
                </button>

              </div>

              <div className="map-controls">

                <label>
                  <input
                    type="checkbox"
                    checked={showPrediction}
                    onChange={e =>
                      setShowPrediction(e.target.checked)
                    }
                  />

                  Show crop health predictions
                </label>

                <span className="map-legend">
                  <span className="green-dot" /> Healthy
                  <span className="red-dot" /> Stressed
                </span>

              </div>

              <div className="map-container">

                <FarmMap
                  farmData={farmData}
                  setFarmData={setFarmData}
                  predictionMap={
                    showPrediction
                      ? tileResult?.prediction_map
                      : null
                  }
                />

              </div>

              {!tileResult && (
                <p className="map-note">
                  Run tiled prediction to display crop-health classifications.
                </p>
              )}

            </section>

            {/* HEALTH DISTRIBUTION */}

            <section className="visual-grid">

              <div className="visual-card">

                <h2>Crop Health Distribution</h2>
                <p>Healthy versus stressed farm area</p>

                <div className="donut-container">

                  <div
                    className="donut-chart"
                    style={{
                      background: `conic-gradient(
                        #26965c 0% ${healthyPercentage}%,
                        #e45b55 ${healthyPercentage}% 100%
                      )`
                    }}
                  >

                    <div className="donut-center">
                      <strong>{stressedPercentage.toFixed(2)}%</strong>
                      <span>Stressed</span>
                    </div>

                  </div>

                  <div className="chart-legend">

                    <p>
                      <span className="green-dot" />
                      Healthy: {healthyPercentage}%
                    </p>

                    <p>
                      <span className="red-dot" />
                      Stressed: {stressedPercentage}%
                    </p>

                  </div>

                </div>

              </div>

              {/* SPECTRAL OVERVIEW */}

              <div className="visual-card">

                <h2>Spectral Overview</h2>
                <p>Hyperspectral data analysis</p>

                <div className="spectral-summary">

                  <div>
                    <strong>
                      {spectralAnalytics?.total_spectral_bands ?? 220}
                    </strong>
                    <span>Total Bands</span>
                  </div>

                  <div>
                    <strong>
                      {spectralAnalytics?.anomalous_band_count ?? 0}
                    </strong>
                    <span>Anomalous Bands</span>
                  </div>

                </div>

                <div className="progress-track">

                  <div
                    className="progress-fill"
                    style={{
                      width: `${
                        (spectralAnalytics?.anomalous_band_count || 0) /
                        (spectralAnalytics?.total_spectral_bands || 220) * 100
                      }%`
                    }}
                  />

                </div>

                <small>Percentage of bands flagged as anomalous</small>

              </div>

            </section>

            {/* TIMELINE */}

            <section className="visual-card">

              <h2>Crop Health Timeline</h2>
              <p>Historical progression of crop health</p>

              {currentSnapshot && (

                <>

                  <div className="timeline-values">

                    <div>
                      <span>Healthy</span>
                      <strong>{currentSnapshot.healthy_percentage}%</strong>
                    </div>

                    <div>
                      <span>Stressed</span>
                      <strong>{currentSnapshot.stressed_percentage}%</strong>
                    </div>

                  </div>

                  <div className="timeline-chart">

                    <svg
                      viewBox="0 0 540 210"
                      preserveAspectRatio="none"
                    >

                      {[40, 80, 120, 160].map(y => (
                        <line
                          key={y}
                          x1="30"
                          y1={y}
                          x2="520"
                          y2={y}
                          stroke="#e6ece7"
                          strokeDasharray="4 4"
                        />
                      ))}

                      <polyline
                        points={timelinePoints}
                        fill="none"
                        stroke="#26965c"
                        strokeWidth="4"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />

                      {timeline.map((item, index) => (
                        <circle
                          key={item.date}
                          cx={40 + index * 110}
                          cy={180 - item.healthy_percentage * 1.5}
                          r={selectedSnapshot === index ? 8 : 5}
                          fill="#26965c"
                        />
                      ))}

                    </svg>

                  </div>

                  {timeline.length > 1 && (

                    <input
                      type="range"
                      min="0"
                      max={timeline.length - 1}
                      value={selectedSnapshot}
                      onChange={e =>
                        setSelectedSnapshot(Number(e.target.value))
                      }
                      className="timeline-slider"
                    />

                  )}

                  <div className="timeline-labels">
                    <span>{timeline[0]?.date}</span>
                    <strong>{currentSnapshot.date}</strong>
                    <span>{timeline[timeline.length - 1]?.date}</span>
                  </div>

                </>

              )}

              {!timeline.length && (
                <p>Historical data is currently unavailable.</p>
              )}

            </section>

          </>

        )}

        {/* ANALYTICS */}

        {activeTab === "analytics" && (

          <>

            <section className="welcome">
              <h2>Spectral Analytics</h2>
              <p>
                Analyze spectral anomalies across hyperspectral bands.
              </p>
            </section>

            <section className="stats">

              <div className="stat-card">
                <h3>Total Spectral Bands</h3>
                <p>{spectralAnalytics?.total_spectral_bands ?? "Loading"}</p>
              </div>

              <div className="stat-card">
                <h3>Anomalous Bands</h3>
                <p>{spectralAnalytics?.anomalous_band_count ?? "Loading"}</p>
              </div>

              <div className="stat-card">
                <h3>Healthy Pixels</h3>
                <p>{farmAnalytics?.healthy_pixels ?? "Loading"}</p>
              </div>

              <div className="stat-card">
                <h3>Stressed Pixels</h3>
                <p>{farmAnalytics?.stressed_pixels ?? "Loading"}</p>
              </div>

            </section>

            <section className="visual-card">

              <h2>Top 15 Spectral Anomalies</h2>

              <p>Percentage of pixels with statistical outlier scores</p>

              <div className="bar-chart">

                {topAnomalies.map(item => (

                  <div className="bar-row" key={item.band}>

                    <span>Band {item.band}</span>

                    <div className="bar-track">
                      <div
                        className="bar-fill"
                        style={{
                          width: `${Math.min(
                            item.percentage / 4 * 100,
                            100
                          )}%`
                        }}
                      />
                    </div>

                    <strong>{item.percentage.toFixed(2)}%</strong>

                  </div>

                ))}

              </div>

              <small>
                Statistical spectral anomalies; not confirmed chemical identification.
              </small>

            </section>

            <section className="visual-card">

              <h2>Detected Anomalous Bands</h2>

              <div className="anomaly-list">

                {(spectralAnalytics?.anomalous_bands || []).map(band => (
                  <span key={band} className="anomaly-tag">
                    Band {band}
                  </span>
                ))}

              </div>

            </section>

          </>

        )}

        {/* PREDICTION */}

        {activeTab === "prediction" && (

          <>

            <section className="welcome">
              <h2>Crop Health Prediction</h2>
              <p>
                Hyperspectral crop classification using the Hybrid CNN–ViT model.
              </p>
            </section>

            <section className="visual-card">

              <h2>Run Model Prediction</h2>

              <div className="action-buttons">

                <button onClick={runPrediction} disabled={loading}>
                  Predict Sample Patch
                </button>

                <button onClick={runTilePrediction} disabled={loading}>
                  Run Tiled Prediction
                </button>

              </div>

              {loading && <p>Processing hyperspectral data...</p>}

              {error && (
                <p className="error-message">{error}</p>
              )}

            </section>

            {prediction && (

              <section className="visual-card">

                <h2>Sample Prediction Result</h2>

                <div className="prediction-result">

                  <span className="prediction-icon">
                    {prediction.predicted_class === 0 ? "🌱" : "⚠️"}
                  </span>

                  <div>
                    <h3>{prediction.classification}</h3>
                    <p>Confidence: {prediction.confidence}%</p>
                  </div>

                </div>

                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{ width: `${prediction.confidence}%` }}
                  />
                </div>

              </section>

            )}

            {tileResult && (

              <section className="visual-card">

                <h2>Tiled Prediction Results</h2>

                <section className="stats">

                  <div className="stat-card">
                    <h3>Total Tiles</h3>
                    <p>{tileResult.total_tiles}</p>
                  </div>

                  <div className="stat-card healthy-card">
                    <h3>Healthy Pixels</h3>
                    <p>{tileResult.healthy_pixels}</p>
                  </div>

                  <div className="stat-card risk-card">
                    <h3>Stressed Pixels</h3>
                    <p>{tileResult.stressed_pixels}</p>
                  </div>

                </section>

                <p>Prediction map generated successfully.</p>

              </section>

            )}

          </>

        )}

        {/* GLOBAL ERROR */}

        {error && activeTab !== "prediction" && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* FOOTER */}

        <footer className="dashboard-footer">
          TerraSpectra | Hyperspectral Crop Disease Forecasting
          <br />
          Geospatial Intelligence | 220 Spectral Bands
        </footer>

      </main>

    </div>

  );

}

export default App;