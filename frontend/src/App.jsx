import { useCallback, useEffect, useMemo, useState } from 'react'
import axios from 'axios'
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  PolarAngleAxis,
  RadialBar,
  RadialBarChart,
  ResponsiveContainer,
  Line,
  LineChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

const API_BASE = 'http://localhost:8000/api'

const initialForm = {
  industry: 'SaaS',
  employees: 25,
  startup_age: 2,
  funding: 2000000,
  revenue: 750000,
  marketing_expense: 140000,
  market_size: 'medium',
  customer_retention: 0.62,
  founder_experience: 7,
}

const riskColor = {
  High: '#ef4444',
  Medium: '#f59e0b',
  Low: '#10b981',
}

const asArray = (value) => (Array.isArray(value) ? value : [])
const asObjectArray = (value) => asArray(value).filter((item) => item && typeof item === 'object')
const asNumber = (value, fallback = 0) => {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : fallback
}
const extractApiError = (error) => {
  const data = error?.response?.data
  if (typeof data === 'string' && data.trim()) return data
  if (data && typeof data === 'object') {
    const firstValue = Object.values(data)[0]
    if (Array.isArray(firstValue) && firstValue.length > 0) return String(firstValue[0])
    if (typeof firstValue === 'string') return firstValue
  }
  if (error?.message) return error.message
  return 'Prediction failed. Check backend availability and input values, then retry.'
}

function App() {
  const [userId, setUserId] = useState('demo-user')
  const [form, setForm] = useState(initialForm)
  const [prediction, setPrediction] = useState(null)
  const [history, setHistory] = useState([])
  const [industryAnalysis, setIndustryAnalysis] = useState([])
  const [benchmark, setBenchmark] = useState(null)
  const [scenarioResults, setScenarioResults] = useState([])
  const [latestRecommendations, setLatestRecommendations] = useState([])
  const [scenarioControls, setScenarioControls] = useState({
    funding: initialForm.funding,
    employees: initialForm.employees,
    revenue: initialForm.revenue,
    marketing_expense: initialForm.marketing_expense,
  })
  const [insights, setInsights] = useState({
    feature_importance: [],
    dataset_distribution: [],
    industry_risk: [],
  })
  const [loading, setLoading] = useState(false)
  const [submitError, setSubmitError] = useState('')

  const industries = useMemo(() => {
    const industryOptions = asObjectArray(insights.industry_risk)
      .map((row) => row.industry)
      .filter((value) => typeof value === 'string' && value.length > 0)
    if (industryOptions.length > 0) {
      return industryOptions
    }
    return ['SaaS', 'Fintech', 'Ecommerce', 'Health']
  }, [insights.industry_risk])

  const fetchDashboard = useCallback(async () => {
    try {
      const [insightRes, historyRes, industryRes, recRes] = await Promise.all([
        axios.get(`${API_BASE}/insights/`),
        axios.get(`${API_BASE}/history/`, { params: { user_id: userId } }),
        axios.get(`${API_BASE}/industry-analysis/`),
        axios.get(`${API_BASE}/recommendations/`, { params: { user_id: userId } }),
      ])
      setInsights({
        feature_importance: asObjectArray(insightRes?.data?.feature_importance),
        dataset_distribution: asObjectArray(insightRes?.data?.dataset_distribution),
        industry_risk: asObjectArray(insightRes?.data?.industry_risk),
      })
      setHistory(asObjectArray(historyRes?.data))
      setIndustryAnalysis(asObjectArray(industryRes?.data?.industries))
      setLatestRecommendations(asArray(recRes?.data?.recommendations).filter((item) => typeof item === 'string'))
    } catch {
      setInsights({ feature_importance: [], dataset_distribution: [], industry_risk: [] })
      setHistory([])
      setIndustryAnalysis([])
      setLatestRecommendations([])
    }
  }, [userId])

  useEffect(() => {
    fetchDashboard()
  }, [fetchDashboard])

  const onChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }))
  }

  const submitPrediction = async (event) => {
    event.preventDefault()
    setLoading(true)
    setSubmitError('')
    try {
      const requestPayload = { ...form, user_id: userId }
      const predictionRes = await axios.post(`${API_BASE}/predict/`, requestPayload)
      setPrediction(predictionRes?.data ?? null)

      try {
        const benchmarkRes = await axios.post(`${API_BASE}/benchmark/`, {
          industry: form.industry,
          employees: form.employees,
          funding: form.funding,
          revenue: form.revenue,
          marketing_expense: form.marketing_expense,
          customer_retention: form.customer_retention,
          founder_experience: form.founder_experience,
          market_size: form.market_size,
        })
        setBenchmark(benchmarkRes?.data ?? null)
      } catch {
        setBenchmark(null)
      }

      await fetchDashboard()
    } catch (error) {
      setSubmitError(extractApiError(error))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const timer = setTimeout(async () => {
      try {
        const response = await axios.post(`${API_BASE}/scenario/`, {
          base: { ...form, user_id: userId },
          scenarios: [
            { label: 'Funding scenario', overrides: { funding: Number(scenarioControls.funding) } },
            { label: 'Team size scenario', overrides: { employees: Number(scenarioControls.employees) } },
            { label: 'Revenue scenario', overrides: { revenue: Number(scenarioControls.revenue) } },
            {
              label: 'Marketing spend scenario',
              overrides: { marketing_expense: Number(scenarioControls.marketing_expense) },
            },
          ],
        })
        setScenarioResults(asArray(response?.data?.scenarios))
      } catch {
        setScenarioResults([])
      }
    }, 350)
    return () => clearTimeout(timer)
  }, [form, scenarioControls, userId])

  const gaugeData = [
    {
      name: 'Survival',
      value: Math.round((prediction?.survival_probability ?? 0) * 100),
      fill: riskColor[prediction?.risk_level ?? 'Medium'],
    },
  ]

  return (
    <main className="space-y-6">
      <header className="glass-card p-6 md:p-8">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <h1 className="text-3xl font-semibold tracking-tight text-white md:text-4xl">
            Small Business Survival Predictor
          </h1>
          <label className="text-sm text-slate-300">
            User ID
            <input
              value={userId}
              onChange={(e) => setUserId(e.target.value)}
              className="ml-2 rounded-lg border border-white/10 bg-slate-900/60 px-3 py-2"
            />
          </label>
        </div>
        <p className="mt-2 text-sm text-slate-300 md:text-base">
          Predict survival probability, track risk signals, and get actionable recommendations.
        </p>
      </header>

      <section className="grid gap-6 lg:grid-cols-3">
        <div className="glass-card p-6">
          <h2 className="text-xl font-semibold text-white">Business Health Score</h2>
          {prediction ? (
            <div className="mt-4 space-y-2">
              <p className="text-4xl font-bold text-violet-300">{prediction.health_score}/100</p>
              <p className="inline-block rounded-full bg-violet-500/20 px-3 py-1 text-sm">{prediction.category}</p>
            </div>
          ) : (
            <p className="mt-3 text-slate-400">Run a prediction to compute health score.</p>
          )}
        </div>
        <div className="glass-card p-6 lg:col-span-2">
          <h2 className="text-xl font-semibold text-white">AI Recommendations</h2>
          <ul className="mt-4 space-y-2 text-slate-200">
            {latestRecommendations.length > 0 ? (
              latestRecommendations.map((item) => <li key={item}>• {item}</li>)
            ) : (
              <li className="text-slate-400">No recommendation available yet for this user.</li>
            )}
          </ul>
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <form onSubmit={submitPrediction} className="glass-card space-y-4 p-6">
          <h2 className="text-xl font-semibold text-white">Input Panel</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="space-y-1 text-sm">
              <span className="text-slate-300">Industry</span>
              <select
                value={form.industry}
                onChange={(e) => onChange('industry', e.target.value)}
                className="w-full rounded-lg border border-white/10 bg-slate-900/60 px-3 py-2"
              >
                {industries.map((industry) => (
                  <option key={industry} value={industry}>
                    {industry}
                  </option>
                ))}
              </select>
            </label>
            {[
              ['employees', 'Employees'],
              ['startup_age', 'Startup Age'],
              ['funding', 'Funding'],
              ['revenue', 'Revenue'],
              ['marketing_expense', 'Marketing Expense'],
              ['customer_retention', 'Customer Retention (0-1)'],
              ['founder_experience', 'Founder Experience'],
            ].map(([key, label]) => (
              <label key={key} className="space-y-1 text-sm">
                <span className="text-slate-300">{label}</span>
                <input
                  type="number"
                  step="any"
                  value={form[key]}
                  onChange={(e) => onChange(key, Number(e.target.value))}
                  className="w-full rounded-lg border border-white/10 bg-slate-900/60 px-3 py-2"
                />
              </label>
            ))}
            <label className="space-y-1 text-sm">
              <span className="text-slate-300">Market Size</span>
              <select
                value={form.market_size}
                onChange={(e) => onChange('market_size', e.target.value)}
                className="w-full rounded-lg border border-white/10 bg-slate-900/60 px-3 py-2"
              >
                {['small', 'medium', 'large'].map((size) => (
                  <option key={size} value={size}>
                    {size}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-violet-500 px-4 py-3 font-medium text-white transition hover:bg-violet-400 disabled:animate-pulse disabled:opacity-70"
          >
            {loading ? 'Predicting...' : 'Run Survival Prediction'}
          </button>
          {submitError ? <p className="text-sm text-rose-300">{submitError}</p> : null}
        </form>

        <div className="glass-card p-6">
          <h2 className="text-xl font-semibold text-white">Results</h2>
          {prediction ? (
            <div className="mt-4 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-slate-300">
                  Survival Probability:{' '}
                  <span className="font-semibold text-white">
                    {asNumber(prediction.survival_probability).toFixed(2)}
                  </span>
                </p>
                <span
                  className="rounded-full px-3 py-1 text-sm font-semibold"
                  style={{
                    color: riskColor[prediction.risk_level],
                    backgroundColor: `${riskColor[prediction.risk_level]}22`,
                  }}
                >
                  {prediction.risk_level} Risk
                </span>
              </div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <RadialBarChart
                    innerRadius="70%"
                    outerRadius="100%"
                    data={gaugeData}
                    startAngle={180}
                    endAngle={0}
                  >
                    <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
                    <RadialBar dataKey="value" cornerRadius={10} />
                    <text x="50%" y="58%" textAnchor="middle" className="fill-slate-100 text-xl font-semibold">
                      {gaugeData[0].value}%
                    </text>
                  </RadialBarChart>
                </ResponsiveContainer>
              </div>
              <div>
                <p className="text-sm font-medium text-slate-300">Top Risk Factors</p>
                <ul className="mt-2 space-y-1 text-sm text-slate-200">
                  {asArray(prediction.top_risk_factors).map((factor) => (
                    <li key={factor}>• {factor}</li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <p className="mt-4 text-slate-400">Submit a company profile to generate prediction insights.</p>
          )}
        </div>
      </section>

      <section className="glass-card p-6">
        <h2 className="text-xl font-semibold text-white">Scenario Simulator (What-if Analysis)</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {[
            ['funding', 'Funding'],
            ['employees', 'Employees'],
            ['revenue', 'Revenue'],
            ['marketing_expense', 'Marketing Expense'],
          ].map(([key, label]) => (
            <label key={key} className="text-sm text-slate-300">
              <div className="mb-1 flex justify-between">
                <span>{label}</span>
                <span>{Math.round(scenarioControls[key])}</span>
              </div>
              <input
                type="range"
                min={key === 'employees' ? 1 : 1000}
                max={key === 'employees' ? 500 : 5000000}
                step={key === 'employees' ? 1 : 1000}
                value={scenarioControls[key]}
                onChange={(e) =>
                  setScenarioControls((prev) => ({
                    ...prev,
                    [key]: Number(e.target.value),
                  }))
                }
                className="w-full accent-violet-400"
              />
            </label>
          ))}
        </div>
        <div className="mt-6 h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={scenarioResults}>
              <XAxis dataKey="label" tick={{ fill: '#94a3b8', fontSize: 10 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="survival_probability" fill="#22d3ee" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="glass-card p-6">
          <h2 className="text-xl font-semibold text-white">Industry Analytics</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={industryAnalysis}>
                <XAxis dataKey="industry" tick={{ fill: '#94a3b8', fontSize: 10 }} angle={-25} textAnchor="end" />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="failure_rate" fill="#fb7185" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="glass-card p-6">
          <h2 className="text-xl font-semibold text-white">Business Benchmarking</h2>
          {benchmark ? (
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {Object.entries(benchmark.successful_benchmark ?? {}).map(([key, value]) => (
                <div key={key} className="rounded-lg border border-white/10 bg-slate-900/40 p-3">
                  <p className="text-xs uppercase tracking-wide text-slate-400">{key}</p>
                  {typeof value === 'string' ? (
                    <>
                      <p className="text-sm text-slate-200">You: {String(benchmark.your_business?.[key] ?? '')}</p>
                      <p className="text-sm text-violet-300">Benchmark: {String(value)}</p>
                    </>
                  ) : (
                    <>
                      <p className="text-sm text-slate-200">You: {asNumber(benchmark.your_business?.[key]).toFixed(2)}</p>
                      <p className="text-sm text-violet-300">Benchmark: {asNumber(value).toFixed(2)}</p>
                    </>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-slate-400">Run prediction to see benchmark comparisons.</p>
          )}
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-3">
        <div className="glass-card h-72 p-4">
          <p className="mb-3 text-sm font-medium text-slate-300">Feature Importance</p>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={insights.feature_importance}>
              <XAxis dataKey="feature" hide />
              <YAxis hide />
              <Tooltip />
              <Bar dataKey="importance" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-card h-72 p-4">
          <p className="mb-3 text-sm font-medium text-slate-300">Survival Probability Distribution</p>
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={insights.dataset_distribution} dataKey="count" nameKey="label" outerRadius={90} label>
                {insights.dataset_distribution.map((_, index) => (
                  <Cell key={index} fill={index === 0 ? '#ef4444' : '#10b981'} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-card h-72 p-4">
          <p className="mb-3 text-sm font-medium text-slate-300">Industry Risk Comparison</p>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={insights.industry_risk}>
              <XAxis dataKey="industry" tick={{ fill: '#94a3b8', fontSize: 10 }} angle={-25} textAnchor="end" />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="risk_score" fill="#f97316" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="glass-card p-6">
        <h2 className="text-xl font-semibold text-white">Prediction History</h2>
        <div className="mt-4 h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={history.map((item) => ({ ...item, ts: new Date(item.created_at).toLocaleTimeString() }))}>
              <XAxis dataKey="ts" tick={{ fill: '#94a3b8', fontSize: 10 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} domain={[0, 1]} />
              <Tooltip />
              <Line type="monotone" dataKey="survival_probability" stroke="#60a5fa" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="text-slate-400">
              <tr>
                <th className="pb-2">Industry</th>
                <th className="pb-2">Probability</th>
                <th className="pb-2">Health Score</th>
                <th className="pb-2">Risk</th>
                <th className="pb-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="text-slate-200">
              {history.map((row) => (
                <tr key={row.id} className="border-t border-white/5">
                  <td className="py-2">{row.industry}</td>
                  <td className="py-2">{asNumber(row.survival_probability).toFixed(2)}</td>
                  <td className="py-2">{asNumber(row.health_score)}</td>
                  <td className="py-2" style={{ color: riskColor[row.risk_level] }}>
                    {row.risk_level}
                  </td>
                  <td className="py-2">{new Date(row.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  )
}

export default App
