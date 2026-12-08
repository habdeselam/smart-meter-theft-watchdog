export type CaseStatus = "queued" | "dispatched" | "confirmed_theft" | "false_alarm";

export interface CaseRecord {
  cons_no: string;
  status: CaseStatus;
  notes: string;
  updated_at: string | null;
}

export interface RiskCutoffs {
  High: number;
  Watchlist: number;
}

export interface ShowcaseMeter {
  key: string;
  label: string;
  cons_no: string;
  description: string;
  probability: number;
  risk_tier: string;
  flag: number;
  lvl_mean: number;
  drop_longest_low_run: number;
  drop_recovery_index: number;
}

export interface OverviewPayload {
  model_meta: {
    version: string;
    model_name: string;
    settings: string;
    n_base_features: number;
    n_total_features: number;
    n_model_features: number;
    cv_ap_oof: number;
    cv_ap_mean: number;
    cv_ap_std: number;
    risk_cutoffs: RiskCutoffs;
    archetypes: string[];
    val_metrics: Record<string, number | string>;
    test_metrics: Record<string, number | string>;
  };
  dataset_summary: {
    total_meters: number;
    active_meters: number;
    inactive_meters: number;
    labelled_active: number;
    unlabelled_active: number;
    val_active: number;
    test_active: number;
    base_theft_rate: number;
  };
  version_progression: Record<
    "v1" | "v2" | "v3",
    { val: Record<string, number | string> | null; test: Record<string, number | string> | null }
  >;
  leaderboard_v3: Array<Record<string, number | string | null>>;
  early_detection_horizons: Array<{
    horizon_days: number;
    horizon_months: number;
    model: string;
    val_ap: number;
    val_pr_auc_trap: number;
    val_top100_hits: number;
    val_roc_auc: number;
    val_f1_opt: number;
  }>;
  active_learning_curve: Array<{
    round: number;
    strategy: string;
    total_labelled: number;
    cumulative_audit_thieves: number;
    val_ap: number;
    val_top100_hits: number;
    val_roc_auc: number;
  }>;
  conformal_val_coverage: {
    alpha: number;
    target_coverage: number;
    honest_coverage: number;
    theft_coverage: number;
    overall_coverage: number;
    certain_honest_pct: number;
    certain_theft_pct: number;
    uncertain_pct: number;
    n_honest: number;
    n_theft: number;
  } | null;
  showcase_meters: ShowcaseMeter[];
}

export interface SearchMeterItem {
  cons_no: string;
  split: string;
  active: boolean;
  probability: number | null;
  risk_tier: string;
  flag: number;
}

export interface DailyPoint {
  date: string;
  raw_kwh: number | null;
  cleaned_kwh: number;
  rolling_30d: number;
  is_filled: boolean;
  is_capped: boolean;
}

export interface MonthlyPoint {
  year: number;
  month: number;
  kwh: number;
  measured_share: number;
  days: number;
}

export interface MeterForensicsPayload {
  source: string;
  split: string;
  dataset_flag: number | null;
  cons_no: string;
  active: boolean;
  predicted_probability: number | null;
  risk_tier: string;
  risk_cutoffs: RiskCutoffs;
  case_record?: CaseRecord;
  period: string;
  daily: DailyPoint[];
  monthly: MonthlyPoint[];
  quality: {
    days: number;
    measured: number;
    coverage: number;
    missing: number;
    negative: number;
    capped: number;
    zero_days: number;
    late_start_days: number | null;
    first_reading_date: string | null;
    last_reading_date: string | null;
    longest_gap_days: number;
    longest_gap_range: string | null;
    longest_low_run: {
      start: string;
      end: string;
      days: number;
      baseline_kwh: number;
      recovery_ratio: number | null;
    } | null;
  };
  rule_notes: string[];
  tamper_impact: {
    detected: boolean;
    tamper_date: string | null;
    tamper_index: number | null;
    pre_drop_daily_kwh: number;
    post_drop_daily_kwh: number;
    counterfactual_daily_kwh: number;
    drop_pct: number;
    drop_duration_days: number;
    recovery_detected: boolean;
    post_recovery_ratio: number;
    estimated_stolen_kwh: number;
    estimated_loss_dzd: number;
    annual_projected_loss_dzd: number;
    tariff_dzd_per_kwh: number;
    measured_share_post: number;
  };
  explanation: {
    base_value: number;
    tree_explainer_probability: number;
    predicted_probability: number;
    risk_tier: string;
    drivers: Array<{
      feature: string;
      label: string;
      value: number;
      shap_value: number;
      direction: "increases_risk" | "decreases_risk";
    }>;
  } | null;
  nearest_twins: {
    nearest_thieves: Array<{
      cons_no: string;
      distance: number;
      similarity: number;
      flag: number;
      lvl_mean: number;
      lvl_std: number;
      drop_longest_low_run: number;
      drop_recovery_index: number;
    }>;
    nearest_honest: Array<{
      cons_no: string;
      distance: number;
      similarity: number;
      flag: number;
      lvl_mean: number;
      lvl_std: number;
      drop_longest_low_run: number;
      drop_recovery_index: number;
    }>;
    local_thief_density: number;
    reference_count: number;
  } | null;
  consensus: {
    supervised_v2: { model: string; probability: number; tier: string };
    knn_neighbor: { model: string; probability: number; tier: string };
    unsupervised_iforest: { model: string; raw_score: number; percentile: number; tier: string };
    novel_anomaly_alert: boolean;
    agreement: string;
  } | null;
  archetype: {
    archetype_id: number;
    archetype_name: string;
    description: string;
    confidence: number;
    cluster_distances: Record<string, number>;
  } | null;
  conformal: {
    prediction_set: string[];
    verdict: string;
    p_value_honest: number;
    p_value_theft: number;
    alpha: number;
    confidence_level: number;
  } | null;
  counterfactual: {
    already_low: boolean;
    flipped_to_low: boolean;
    current_probability: number;
    counterfactual_probability: number;
    risk_reduction: number;
    target_threshold: number;
    changes: Array<{
      feature: string;
      label: string;
      current_value: number;
      suggested_value: number;
    }>;
    summary: string;
  } | null;
}

export interface DriftResponse {
  scenario?: string;
  source?: string;
  overall_status: string;
  n_batch: number;
  mean_psi: number;
  max_psi: number;
  n_moderate: number;
  n_severe: number;
  drifted_features: Array<{
    feature: string;
    label: string;
    psi: number;
    ks_stat: number;
    ks_pvalue: number;
    status: string;
    ref_mean: number;
    batch_mean: number;
  }>;
}

export interface RoiResponse {
  breakeven_probability: number;
  optimal_k: number;
  optimal_threshold: number;
  expected_thieves_found: number;
  expected_gross_recovery_dzd: number;
  total_cost_dzd: number;
  expected_net_profit_dzd: number;
  roi_pct: number;
  revenue_per_thief_dzd: number;
  curve: Array<{
    k: number;
    cutoff_probability: number;
    expected_thieves: number;
    gross_recovery_dzd: number;
    cost_dzd: number;
    net_profit_dzd: number;
  }>;
}

export interface BatchResponse {
  scope: string;
  total_meters: number;
  active_count: number;
  inactive_count: number;
  has_labels: boolean;
  risk_cutoffs?: RiskCutoffs;
  metrics: {
    pr_auc: number;
    roc_auc: number;
    f1: number;
    top100_hits: number;
    top100_rate: number;
    top_k: number;
    top_k_hits: number;
    top_k_rate: number;
    base_rate: number;
    lift_top_k: number;
    lift_top100: number;
    top100_cutoff: number;
    total_thieves: number;
  } | null;
  tier_counts: Array<{ tier: string; count: number }>;
  histogram: Array<{ bin_start: number; bin_end: number; bin_label: string; count: number }>;
  lift_curve: Array<{
    budget: number;
    thieves_found: number;
    hit_rate: number;
    random_thieves: number;
    lift: number;
  }>;
  drift: DriftResponse;
  roi: RoiResponse;
  queue: Array<{
    rank: number;
    cons_no: string;
    probability: number;
    risk_tier: string;
    flag: number | null;
    case_status?: CaseStatus;
    case_notes?: string;
    lvl_mean: number;
    lvl_std: number;
    drop_longest_low_run: number;
    drop_recovery_index: number;
  }>;
}

export interface ActiveLearningQuery {
  rank: number;
  cons_no: string;
  probability: number;
  iforest_percentile: number | null;
  strategy_score: number;
  strategy: string;
  risk_tier: string;
  demo_oracle_label: number;
  lvl_mean: number;
  lvl_std: number;
  drop_longest_low_run: number;
  drop_recovery_index: number;
}

export interface ResearchSummaryPayload {
  dataset_audit: {
    raw_meters: number;
    active_meters: number;
    inactive_meters: number;
    raw_thieves: number;
    raw_theft_rate_pct: number;
    raw_days: number;
    reindexed_days: number;
    date_range: string;
    missing_calendar_day: string;
    sha256: string;
    kaggle_misaligned_ids: number;
    raw_max_kwh: number;
    clean_max_kwh: number;
    raw_missing_pct: number;
    late_start_missing_pct: number;
    post_install_gap_pct: number;
    thief_gap_rate_pct: number;
    honest_gap_rate_pct: number;
    zero_reading_pct: number;
    cleaning_rules: Array<{ step: number; title: string; detail: string }>;
    spike_capping_ablation: Array<{ rule: string; readings_capped: string; worst_cap: string; selected: boolean }>;
    behavioral_stats: Array<{ indicator: string; honest: string; thief: string; p_value: string }>;
  };
  split_partitions: Array<{
    split: string;
    total: number;
    inactive: number;
    active: number;
    active_thieves: number;
    active_theft_pct: number;
    labels_visible: boolean;
    train_share_label: string;
    role: string;
  }>;
  ssl_mechanisms: Array<{
    name: string;
    status: string;
    summary: string;
    finding: string;
  }>;
  feature_taxonomy: Array<{
    prefix: string;
    category: string;
    version: string;
    module: string;
    count: number;
    question: string;
    scope: string;
    features: Array<{ name: string; label: string }>;
  }>;
  v1_leaderboard: Array<{
    model: string;
    settings: string;
    paradigm: string;
    pr_auc: number;
    "pr_auc std": number | null;
    top100_hits: number;
    "f1 at 0.5": number;
    roc_auc: number;
    "f1 threshold": number | null;
    "same scores as": string | null;
    "tied with best": boolean;
  }>;
  v1_self_training_audit: Array<{
    setting: string;
    pr_auc: number;
    pr_auc_std: number | null;
    top100_hits: number;
    roc_auc: number;
    pseudo_thieves_wrong: string;
    pseudo_honest_thieves: string;
  }>;
  v1_rf_100pct: Array<Record<string, number | string | null>>;
  v1_audit_budget: Array<{
    budget: number;
    model: string;
    thieves_found: number;
    hit_rate_pct: number;
    lift_vs_random: number;
    recall_of_thieves_pct: number;
  }>;
  v2_leaderboard: Array<Record<string, number | string | null>>;
  v3_leaderboard: Array<Record<string, number | string | null>>;
  v4_leaderboard: Array<Record<string, number | string | null>>;
  v4_promotion_gate: {
    ref_model: string;
    ref_cv_ap_oof: number;
    ref_val_ap: number;
    best_cv_challenger: string;
    best_cv_ap_oof: number;
    best_val_challenger: string;
    best_val_ap: number;
    decision: string;
  };
  post_audit_calibration: Array<Record<string, number | string | null>>;
  shap_global_v1: Array<{
    feature: string;
    knn_mean_abs_shap: number;
    knn_thief_mean_shap: number;
    knn_vac_fp_mean_shap: number;
    rf_mean_abs_shap: number;
    knn_rank: number;
    rf_rank: number;
  }>;
  statistical_tests: Array<Record<string, number | string | null>>;
  master_progression: Array<{
    model: string;
    paradigm: string;
    n_features: number;
    cv_ap_oof: number | null;
    val_pr_auc: number;
    val_top100: number;
    test_pr_auc: number | null;
    test_top100: number | null;
    test_roc: number | null;
    status: string;
  }>;
  selection_criteria: Array<{ criterion: string; detail: string }>;
  algorithm_theory: Array<{ name: string; equation: string; role: string }>;
  repository: { github_url: string; report_pdf_url: string };
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () =>
    fetchJson<{ status: string; version: string; model_name: string; total_meters: number; active_meters: number }>(
      "/api/health"
    ),
  overview: () => fetchJson<OverviewPayload>("/api/overview"),
  searchMeters: (q: string, limit = 15, split = "all") =>
    fetchJson<{ items: SearchMeterItem[] }>(
      `/api/meters/search?q=${encodeURIComponent(q)}&limit=${limit}&split=${encodeURIComponent(split)}`
    ),
  forensics: (consNo: string, tariff = 5.35, alpha = 0.1) =>
    fetchJson<MeterForensicsPayload>(
      `/api/meters/${encodeURIComponent(consNo)}/forensics?tariff=${tariff}&alpha=${alpha}`
    ),
  uploadMeterForensics: (file: File, consNo?: string, tariff = 5.35, alpha = 0.1) => {
    const fd = new FormData();
    fd.append("file", file);
    const qs = new URLSearchParams({ tariff: String(tariff), alpha: String(alpha) });
    if (consNo) qs.set("cons_no", consNo);
    return fetchJson<MeterForensicsPayload>(`/api/meters/upload-forensics?${qs.toString()}`, {
      method: "POST",
      body: fd,
    });
  },
  ticketUrl: (consNo: string, tariff = 5.35) =>
    `/api/meters/${encodeURIComponent(consNo)}/ticket?tariff=${tariff}`,
  simulate: (payload: {
    baseline_kwh: number;
    summer_boost: number;
    drop_days: number;
    recovery_ratio: number;
    noise_pct: number;
    tariff_dzd: number;
    alpha: number;
  }) =>
    fetchJson<MeterForensicsPayload>("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  scoreBatch: (params: {
    scope: string;
    top_k: number;
    recovered_kwh: number;
    tariff: number;
    visit_cost: number;
    max_budget: number;
  }) => {
    const qs = new URLSearchParams({
      scope: params.scope,
      top_k: String(params.top_k),
      recovered_kwh: String(params.recovered_kwh),
      tariff: String(params.tariff),
      visit_cost: String(params.visit_cost),
      max_budget: String(params.max_budget),
    });
    return fetchJson<BatchResponse>(`/api/batch/score?${qs.toString()}`);
  },
  uploadBatch: (
    file: File,
    params: { top_k: number; recovered_kwh: number; tariff: number; visit_cost: number; max_budget: number }
  ) => {
    const fd = new FormData();
    fd.append("file", file);
    const qs = new URLSearchParams({
      top_k: String(params.top_k),
      recovered_kwh: String(params.recovered_kwh),
      tariff: String(params.tariff),
      visit_cost: String(params.visit_cost),
      max_budget: String(params.max_budget),
    });
    return fetchJson<BatchResponse>(`/api/batch/upload?${qs.toString()}`, {
      method: "POST",
      body: fd,
    });
  },
  analyzeDrift: (scenario: string, file?: File) => {
    if (file) {
      const fd = new FormData();
      fd.append("file", file);
      return fetchJson<DriftResponse>(`/api/drift/analyze?scenario=upload`, { method: "POST", body: fd });
    }
    return fetchJson<DriftResponse>(`/api/drift/analyze?scenario=${encodeURIComponent(scenario)}`, {
      method: "POST",
    });
  },
  activeLearningQueries: (strategy: string, n = 10, exclude: string[] = []) =>
    fetchJson<{ strategy: string; pool_size: number; queries: ActiveLearningQuery[] }>(
      `/api/active-learning/queries?strategy=${encodeURIComponent(strategy)}&n=${n}&exclude=${encodeURIComponent(
        exclude.join(",")
      )}`
    ),
  activeLearningRetrain: (feedback: Array<{ cons_no: string; label: number }>) =>
    fetchJson<{
      n_added: number;
      total_labelled: number;
      before_metrics: Record<string, number>;
      after_metrics: Record<string, number>;
      elapsed_ms: number;
    }>("/api/active-learning/retrain", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ feedback }),
    }),
  meterSeries: (consNo: string) =>
    fetchJson<{
      cons_no: string;
      period: string;
      daily: Array<{ date: string; cleaned_kwh: number; rolling_30d: number }>;
    }>(`/api/meters/${encodeURIComponent(consNo)}/series`),
  batchExportUrl: (scope: string, topK = 100, format: "xlsx" | "csv" = "xlsx") =>
    `/api/batch/export?scope=${encodeURIComponent(scope)}&top_k=${topK}&format=${format}`,
  cases: (status?: CaseStatus) =>
    fetchJson<{
      cases: CaseRecord[];
      counts: Record<CaseStatus, number>;
      confirmed_feedback: Array<{
        cons_no: string;
        label: number;
        status: CaseStatus;
        notes: string;
        updated_at: string;
      }>;
    }>(status ? `/api/cases?status=${encodeURIComponent(status)}` : "/api/cases"),
  getCase: (consNo: string) => fetchJson<CaseRecord>(`/api/cases/${encodeURIComponent(consNo)}`),
  upsertCase: (consNo: string, status: CaseStatus, notes: string) =>
    fetchJson<CaseRecord>(`/api/cases/${encodeURIComponent(consNo)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status, notes }),
    }),
  deleteCase: (consNo: string) =>
    fetchJson<{ cons_no: string; deleted: boolean }>(`/api/cases/${encodeURIComponent(consNo)}`, {
      method: "DELETE",
    }),
  researchSummary: () => fetchJson<ResearchSummaryPayload>("/api/research-summary"),
  reportFigureUrl: (filename: string) => `/api/report/figures/${encodeURIComponent(filename)}`,
  reportPdfUrl: (download = false) => (download ? "/api/report/pdf?download=1" : "/api/report/pdf"),
  sampleCsvUrl: (kind: "single" | "batch") => `/api/samples/csv?kind=${kind}`,
};
