import React, { useEffect, useState } from 'react'
import { AreaChart } from 'lucide-react'
import { api } from '../api/client'
import { formatSocTimestamp } from '../utils/timestamps'

const fields = [['accuracy', 'Accuracy'], ['precision', 'Precision'], ['recall', 'Recall'], ['f1_score', 'F1']]
const score = value => Number.isFinite(value) ? `${(value * 100).toFixed(2)}%` : 'Unavailable'
const input = 'rounded-md border border-slate-700 bg-slate-950 p-2 text-slate-100'

export function EvaluationLab() {
  const [runs, setRuns] = useState(null)
  const [selected, select] = useState('')
  const [dataset, setDataset] = useState('UNSW-NB15')
  const [model, setModel] = useState('Random Forest')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function refresh() {
    try {
      const result = await api.getEvaluationRuns()
      setRuns(result)
      select(previous => previous || result[0]?.run_id || '')
    } catch (err) {
      setError(err.message)
    }
  }
  useEffect(() => { refresh() }, [])

  async function evaluate(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const result = await api.runEvaluation(dataset, model)
      select(result.run_id)
      await refresh()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const run = runs?.find(item => item.run_id === selected)
  return <div className="space-y-5 p-4 sm:p-8">
    <header className="border-b border-slate-800 pb-4">
      <h1 className="flex items-center gap-2 text-2xl font-semibold"><AreaChart className="text-cyan-300" /> Model evaluation</h1>
      <p className="mt-1 text-sm text-slate-400">Held-out dataset results. Live Isolation Forest observations appear in the SOC pipeline.</p>
    </header>
    {error && <p role="alert" className="text-rose-300">{error}</p>}
    <form onSubmit={evaluate} className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-800 bg-[#121d2e] p-4">
      <label className="flex flex-col gap-1 text-sm">Dataset<select className={input} value={dataset} onChange={e => setDataset(e.target.value)}>
        <option>UNSW-NB15</option><option>CICIDS2017</option>
      </select></label>
      <label className="flex flex-col gap-1 text-sm">Model<select className={input} value={model} onChange={e => setModel(e.target.value)}>
        <option>Random Forest</option><option>Decision Tree</option>
      </select></label>
      <button disabled={busy} className="rounded-md bg-cyan-300 px-4 py-2 text-sm font-semibold text-slate-950 disabled:opacity-50">{busy ? 'Evaluating…' : 'Run evaluation'}</button>
    </form>
    <section className="space-y-4 rounded-xl border border-slate-800 bg-[#121d2e] p-5">
      <h2 className="font-semibold">Saved results</h2>
      {runs === null ? <p className="text-sm text-slate-400">Evaluation history unavailable.</p> :
        runs.length === 0 ? <p className="text-sm text-slate-400">No evaluation runs in this database.</p> :
          <label className="block text-sm">Run<span className="sr-only"> selection</span>
            <select className={`${input} mt-1 block max-w-full`} value={selected} onChange={e => select(e.target.value)}>
              {runs.map(item => <option key={item.run_id} value={item.run_id}>{item.dataset_name} · {item.model_type} · {item.run_id}</option>)}
            </select>
          </label>}
      {run && <>
        <p className="text-sm text-slate-400">{formatSocTimestamp(run.evaluated_at)} · {run.metrics_summary?.test_samples ?? 'Unknown'} held-out rows</p>
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">{fields.map(([name, label]) => <div key={name} className="rounded-md border border-slate-700 p-3">
          <dt className="text-sm text-slate-400">{label}</dt><dd className="font-mono text-lg">{score(run[name])}</dd>
        </div>)}</dl>
        {run.confusion_matrix?.length === 2 && <table className="w-full text-left text-sm sm:w-auto"><caption className="pb-2 text-left font-medium">Confusion matrix</caption>
          <thead><tr><th className="pr-4">Actual</th><th className="px-3">Predicted benign</th><th className="px-3">Predicted attack</th></tr></thead>
          <tbody>{run.confusion_matrix.map((row, index) => <tr key={index}><th>{index === 0 ? 'Benign' : 'Attack'}</th>{row.map((value, col) => <td className="px-3 py-1 font-mono" key={col}>{value}</td>)}</tr>)}</tbody>
        </table>}
        <p className="text-xs text-slate-400">{run.metrics_summary?.provenance_citation || 'Dataset citation unavailable.'} Dataset scores describe the saved evaluation and its test split.</p>
        {!!Object.keys(run.feature_importance || {}).length && <details><summary className="cursor-pointer text-sm">Feature importance</summary>
          <dl className="mt-2 space-y-1 text-xs">{Object.entries(run.feature_importance).slice(0, 12).map(([label,value]) => <div className="flex flex-wrap gap-x-3" key={label}><dt>{label}</dt><dd className="font-mono">{value}</dd></div>)}</dl>
        </details>}
      </>}
    </section>
  </div>
}
