export interface CalculatorModeMetadata {
  id: string;
  label: string;
  execution: "sync" | "async";
}

export interface CalculatorMetadata {
  id: string;
  name: string;
  category: string;
  category_label: string;
  description: string;
  endpoint: string;
  execution: "sync" | "async";
  mode_field: string | null;
  modes: CalculatorModeMetadata[];
}

export interface DiscoveryResponse {
  calculators: CalculatorMetadata[];
}

export interface TransferFunctionInput {
  type: "tf";
  numerator: number[];
  denominator: number[];
  dt?: number | null;
}

export interface StateSpaceInput {
  type: "ss";
  A: number[][];
  B: number[][];
  C: number[][];
  D: number[][];
  dt?: number | null;
}

export type SystemInput = TransferFunctionInput | StateSpaceInput;

export interface NyquistRequest {
  system: SystemInput;
  omega_start?: number | null;
  omega_end?: number | null;
  num_points?: number;
}

export interface ComplexNumber {
  re: number;
  im: number;
}

export interface WarningItem {
  code: string;
  message: string;
}

export interface NyquistBranch {
  omega: (number | null)[];
  real: (number | null)[];
  imag: (number | null)[];
}

export interface NyquistPlotData {
  positive_branch: NyquistBranch;
  negative_branch: NyquistBranch;
}

export interface PlotWrapper<T = NyquistPlotData> {
  id: string;
  type: string;
  title: string;
  data: T;
}

export interface TableColumn {
  key: string;
  label: string;
  unit?: string;
}

export interface TableWrapper {
  id: string;
  title: string;
  columns: TableColumn[];
  rows: Record<string, unknown>[];
}

export interface NyquistResults {
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
  num_open_loop_rhp_poles: number;
  num_encirclements: number;
  is_stable: boolean;
  gain_margin_db: number | null;
  gain_margin_freq: number | null;
  phase_margin_deg: number | null;
  phase_margin_freq: number | null;
}

export interface ResponseEnvelope<T> {
  status: "success";
  calculator: string;
  results: T;
  plots: PlotWrapper[];
  tables: TableWrapper[];
  warnings: WarningItem[];
}

export type NyquistResponse = ResponseEnvelope<NyquistResults>;

export interface BodeRequest {
  system: SystemInput;
  omega_start?: number | null;
  omega_end?: number | null;
  num_points?: number;
}

export interface BodePlotData {
  frequency: (number | null)[];
  magnitude_db: (number | null)[];
  phase_deg: (number | null)[];
}

export interface BodeResults {
  gain_margin_db: number | null;
  gain_margin_freq: number | null;
  phase_margin_deg: number | null;
  phase_margin_freq: number | null;
  bandwidth_freq: number | null;
  is_stable: boolean;
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
}

export type BodeResponse = ResponseEnvelope<BodeResults>;

export interface PoleZeroRequest {
  system: SystemInput;
}

export interface PoleZeroPlotData {
  domain: "continuous" | "discrete";
  dt: number | null;
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
}

export interface PoleZeroResults {
  domain: "continuous" | "discrete";
  dt: number | null;
  stability_status: "stable" | "marginally_stable" | "unstable";
  is_stable: boolean;
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
  num_poles: number;
  num_zeros: number;
  unstable_pole_count: number;
  boundary_pole_count: number;
}

export type PoleZeroResponse = ResponseEnvelope<PoleZeroResults>;

export interface RouthHurwitzRequest {
  system: SystemInput;
  characteristic_target?: "denominator" | "closed_loop";
}

export interface CharacteristicPolynomialInfo {
  coefficients: number[];
  text: string;
  latex: string;
}

export interface AuxiliaryPolynomialInfo {
  row_label: string;
  coefficients: number[];
  text: string;
  latex: string;
}

export interface RouthHurwitzResults {
  characteristic_target: "denominator" | "closed_loop";
  characteristic_polynomial: CharacteristicPolynomialInfo;
  stability_status: "stable" | "marginally_stable" | "unstable";
  is_stable: boolean;
  sign_changes: number;
  rhp_root_count: number;
  lhp_root_count: number;
  jw_root_count: number;
  special_cases: ("zero_in_first_column" | "row_of_zeros")[];
  first_column: (number | null)[];
  auxiliary_polynomials: AuxiliaryPolynomialInfo[];
}

export type RouthHurwitzResponse = ResponseEnvelope<RouthHurwitzResults>;

export interface RootLocusRequest {
  system: SystemInput;
  gain_start?: number | null;
  gain_end?: number | null;
  num_points?: number | null;
}

export interface AsymptoteInfo {
  count: number;
  centroid: number | null;
  angles_deg: number[];
}

export interface GainPointItem {
  point: ComplexNumber;
  gain: number;
}

export interface GainRangeInfo {
  min: number | null;
  max: number | null;
  num_points: number;
}

export interface RootLocusBranch {
  branch_index: number;
  real: (number | null)[];
  imag: (number | null)[];
}

export interface RootLocusPlotData {
  domain: "continuous" | "discrete";
  dt: number | null;
  gains: (number | null)[];
  branches: RootLocusBranch[];
  open_loop_poles: ComplexNumber[];
  open_loop_zeros: ComplexNumber[];
  asymptotes: AsymptoteInfo;
  breakaway_points: GainPointItem[];
  stability_boundary_crossings: GainPointItem[];
}

export interface RootLocusResults {
  domain: "continuous" | "discrete";
  dt: number | null;
  open_loop_poles: ComplexNumber[];
  open_loop_zeros: ComplexNumber[];
  num_branches: number;
  asymptotes: AsymptoteInfo;
  breakaway_points: GainPointItem[];
  imaginary_axis_crossings: GainPointItem[];
  stability_boundary_crossings: GainPointItem[];
  gain_range: GainRangeInfo;
}

export type RootLocusResponse = ResponseEnvelope<RootLocusResults>;

export interface SymbolicExpression {
  text: string;
  latex: string;
}

export interface StateSpaceToTfRequest {
  system: StateSpaceInput;
}

export interface StateSpaceToTfResults {
  domain: "continuous" | "discrete";
  dt: number | null;
  state_order: number;
  tf_order: number;
  numerator: number[];
  denominator: number[];
  expression: SymbolicExpression;
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
  hidden_modes: ComplexNumber[];
  dc_gain: number | null;
}

export type StateSpaceToTfResponse = ResponseEnvelope<StateSpaceToTfResults>;

export type TimeDomainInputSignal =
  | { type: "step"; amplitude: number }
  | { type: "impulse"; amplitude: number }
  | { type: "ramp"; slope: number }
  | { type: "sine"; amplitude: number; frequency_rad: number; phase_deg: number }
  | { type: "square"; amplitude: number; frequency_rad: number; duty_cycle: number }
  | { type: "expression"; expression: string };

export interface TimeDomainRequest {
  system: SystemInput;
  loop_mode?: "open_loop" | "unity_closed_loop";
  input_signal: TimeDomainInputSignal;
  initial_state?: number[] | null;
  t_start?: number | null;
  t_end?: number | null;
  num_points?: number | null;
}

export interface TimeRangeInfo {
  start: number;
  end: number;
  num_points: number;
}

export interface TimeDomainMetrics {
  rise_time: number | null;
  settling_time: number | null;
  peak_time: number | null;
  peak_value: number | null;
  overshoot_pct: number | null;
  steady_state_value: number | null;
  steady_state_error: number | null;
}

export interface TimeDomainPlotData {
  domain: "continuous" | "discrete";
  dt: number | null;
  time: number[];
  response: (number | null)[];
  input: (number | null)[];
}

export interface TimeDomainResults {
  domain: "continuous" | "discrete";
  dt: number | null;
  loop_mode: "open_loop" | "unity_closed_loop";
  input_type: "step" | "impulse" | "ramp" | "sine" | "square" | "expression";
  is_stable: boolean;
  time_range: TimeRangeInfo;
  metrics: TimeDomainMetrics;
  expression_parsed: SymbolicExpression | null;
}

export type TimeDomainResponse = ResponseEnvelope<TimeDomainResults>;

export interface FieldError {
  path: (string | number)[];
  code: string;
  message: string;
}

export interface ErrorDetail {
  code: string;
  message: string;
  fields?: FieldError[];
}

export interface ErrorResponse {
  error: ErrorDetail;
}

// ============================================================================
// Shared Async Job Types (Contract §5.2 - §5.3)
// ============================================================================

export type JobState = "queued" | "running" | "completed" | "failed";

export interface AcceptedJobResponse {
  status: "accepted";
  calculator: string;
  job_id: string;
  job_state: "queued";
}

export interface JobErrorDetail {
  code: string;
  message: string;
}

export interface JobStatusResponse<TResult = unknown> {
  job_id: string;
  job_state: JobState;
  result?: ResponseEnvelope<TResult>;
  error?: JobErrorDetail;
}

// ============================================================================
// Signals & Systems: Convolution Types
// ============================================================================

export type ContinuousSignalPreset =
  | "rect"
  | "step"
  | "exp_decay"
  | "ramp"
  | "triangle"
  | "sine_pulse";

export interface ContinuousSignalInput {
  kind: "preset" | "expression";
  preset?: ContinuousSignalPreset;
  amplitude?: number;
  shift?: number;
  width?: number;
  decay?: number;
  frequency?: number;
  expression?: string;
}

export interface ContinuousConvolutionRequest {
  mode: "continuous";
  x_signal: ContinuousSignalInput;
  h_signal: ContinuousSignalInput;
  t_start?: number;
  t_end?: number;
  num_points?: number;
}

export interface DiscreteSequenceInput {
  kind: "sequence" | "expression";
  values?: number[];
  start_index?: number;
  expression?: string;
  n_start?: number;
  n_end?: number;
}

export interface DiscreteConvolutionRequest {
  mode: "discrete";
  x_sequence: DiscreteSequenceInput;
  h_sequence: DiscreteSequenceInput;
}

export type ConvolutionRequest = ContinuousConvolutionRequest | DiscreteConvolutionRequest;

export interface ConvolutionPlotData {
  mode: "continuous" | "discrete";
  x: number[];
  x_values: number[];
  h: number[];
  h_values: number[];
  y: number[];
  y_values: number[];
  x_label: string;
  h_label: string;
  y_label: string;
}

export interface ConvolutionResults {
  mode: "continuous" | "discrete";
  x_expression: string;
  h_expression: string;
  x_latex: string;
  h_latex: string;
  y_start: number;
  y_end: number;
  y_length: number;
  y_start_index: number | null;
  dt: number | null;
  peak_value: number | null;
  peak_magnitude: number | null;
  peak_at: number | null;
  energy: number | null;
  area_or_sum: number | null;
}

export type ConvolutionSyncResponse = ResponseEnvelope<ConvolutionResults>;
export type ConvolutionPostResponse = ConvolutionSyncResponse | AcceptedJobResponse;

// ============================================================================
// Signals & Systems: Fourier Series Types
// ============================================================================

export type FourierPreset =
  | "square"
  | "triangle"
  | "sawtooth"
  | "half_wave"
  | "full_wave";

export interface PiecewiseSegmentInput {
  start: number;
  end: number;
  expression: string;
}

export interface PiecewiseFourierInput {
  type: "piecewise";
  period: number;
  t_start?: number;
  segments: PiecewiseSegmentInput[];
}

export interface PresetFourierInput {
  type: "preset";
  preset: FourierPreset;
  period: number;
  amplitude?: number;
  duty_cycle?: number;
  dc_offset?: number;
}

export type FourierSignalInput = PiecewiseFourierInput | PresetFourierInput;

export interface FourierSeriesRequest {
  input: FourierSignalInput;
  num_harmonics?: number;
  num_plot_points?: number;
}

export interface HarmonicCoefficient {
  n: number;
  freq_hz: number;
  omega: number;
  an: number;
  bn: number;
  magnitude: number;
  phase_deg: number;
}

export interface FourierReconstructionPlotData {
  t: number[];
  original: number[];
  reconstructed: number[];
  period: number;
  t_start: number;
  num_harmonics: number;
}

export interface FourierSpectrumPlotData {
  n: number[];
  freq_hz: number[];
  magnitude: number[];
  phase_deg: number[];
  an: number[];
  bn: number[];
}

export interface FourierSeriesResults {
  period: number;
  t_start: number;
  fundamental_freq_hz: number;
  fundamental_omega: number;
  num_harmonics: number;
  a0: number;
  an: number[];
  bn: number[];
  harmonics: HarmonicCoefficient[];
  dc_power: number;
  rms_value: number;
  truncated_rms_value: number;
  parseval_energy_ratio: number;
  series_latex: string;
  symmetry: "even" | "odd" | "half_wave" | "none";
}

export type FourierSeriesResponse = ResponseEnvelope<FourierSeriesResults>;

// ============================================================================
// Signals & Systems: Laplace Transform Types
// ============================================================================

export type LaplaceOperation = "forward" | "inverse";
export type LaplaceForwardPreset =
  | "impulse"
  | "step"
  | "ramp"
  | "exp_decay"
  | "damped_sine"
  | "damped_cosine"
  | "shifted_step";

export interface ForwardLaplaceInput {
  kind: "expression" | "preset";
  expression?: string;
  preset?: LaplaceForwardPreset;
  amplitude?: number;
  decay?: number;
  omega?: number;
  shift?: number;
}

export interface InverseLaplaceInput {
  kind: "expression" | "rational";
  expression?: string;
  numerator?: number[];
  denominator?: number[];
  delay?: number;
}

export interface ForwardLaplaceRequest {
  operation: "forward";
  input: ForwardLaplaceInput;
  t_start?: number;
  t_end?: number;
  num_points?: number;
}

export interface InverseLaplaceRequest {
  operation: "inverse";
  input: InverseLaplaceInput;
  t_start?: number;
  t_end?: number;
  num_points?: number;
}

export type LaplaceRequest = ForwardLaplaceRequest | InverseLaplaceRequest;

export interface LaplaceRocInfo {
  condition: string;
  latex: string;
  sigma_min: number | null;
}

export interface LaplaceWaveformPlotData {
  t: number[];
  values: number[];
}

export interface LaplaceResults {
  operation: LaplaceOperation;
  input_expression: SymbolicExpression;
  output_expression: SymbolicExpression | null;
  partial_fraction_latex: string | null;
  roc: LaplaceRocInfo | null;
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
  initial_value: number | null;
  final_value: number | null;
}

export type LaplaceResponse = ResponseEnvelope<LaplaceResults>;

// ============================================================================
// Signals & Systems: Z-Transform Types
// ============================================================================

export type ZOperation = "forward" | "inverse";
export type ZForwardPreset =
  | "impulse"
  | "step"
  | "ramp"
  | "exponential"
  | "damped_sine"
  | "damped_cosine"
  | "shifted_step";

export interface ForwardZInput {
  kind: "expression" | "preset" | "sequence";
  expression?: string;
  preset?: ZForwardPreset;
  amplitude?: number;
  base?: number;
  omega?: number;
  shift?: number;
  values?: number[];
  start_index?: number;
}

export interface InverseZInput {
  kind: "expression" | "rational";
  expression?: string;
  numerator?: number[];
  denominator?: number[];
  convention?: "z_inv" | "z";
}

export interface ForwardZRequest {
  operation: "forward";
  input: ForwardZInput;
  n_end?: number;
}

export interface InverseZRequest {
  operation: "inverse";
  input: InverseZInput;
  n_end?: number;
}

export type ZTransformRequest = ForwardZRequest | InverseZRequest;

export interface ZRocInfo {
  condition: string;
  latex: string;
  radius_min: number | null;
}

export interface ZSequencePlotData {
  n: number[];
  values: number[];
}

export interface ZPoleZeroPlotData {
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
  roc_radius: number | null;
}

export interface ZTransformResults {
  operation: ZOperation;
  input_expression: SymbolicExpression;
  output_expression: SymbolicExpression | null;
  partial_fraction_latex: string | null;
  roc: ZRocInfo | null;
  poles: ComplexNumber[];
  zeros: ComplexNumber[];
  is_bibo_stable: boolean | null;
  initial_value: number | null;
  final_value: number | null;
}

export type ZTransformResponse = ResponseEnvelope<ZTransformResults>;

// ============================================================================
// Signals & Systems: Sampling Calculator Types
// ============================================================================

export interface ToneComponentInput {
  amplitude: number;
  freq_hz: number;
  phase_deg?: number;
}

export interface TonesSignalInput {
  kind: "tones";
  components: ToneComponentInput[];
  dc_offset?: number;
}

export interface ExpressionSignalInput {
  kind: "expression";
  expression: string;
}

export type SamplingSignalInput = TonesSignalInput | ExpressionSignalInput;

export interface SamplingRequest {
  signal: SamplingSignalInput;
  sampling_rate_hz: number;
  t_start?: number;
  t_end?: number;
  num_continuous_points?: number;
}

export interface SamplingComparisonPlotData {
  t_continuous: number[];
  continuous_values: number[];
  t_sampled: number[];
  sampled_values: number[];
  sampling_rate_hz: number;
  nyquist_rate_hz: number | null;
}

export interface SamplingResults {
  expression: SymbolicExpression;
  f_max_hz: number | null;
  nyquist_rate_hz: number | null;
  min_sampling_freq_hz: number | null;
  sampling_rate_hz: number;
  sampling_period_s: number;
  oversampling_ratio: number | null;
  rate_status: "adequate" | "critical" | "undersampled" | "indeterminate";
  detected_frequencies_hz: number[];
  num_samples: number;
}

export type SamplingResponse = ResponseEnvelope<SamplingResults>;

// ============================================================================
// Signals & Systems: EE Waveform Generator Types
// ============================================================================

export type WaveformType =
  | "sine"
  | "square"
  | "triangle"
  | "sawtooth"
  | "single_pulse"
  | "pulse_train"
  | "step"
  | "ramp"
  | "impulse"
  | "half_wave"
  | "full_wave"
  | "three_phase";

export interface WaveformRequest {
  waveform_type: WaveformType;
  amplitude?: number;
  frequency_hz?: number;
  phase_deg?: number;
  dc_offset?: number;
  duty_cycle?: number;
  delay_s?: number;
  pulse_width_s?: number;
  phase_sequence?: "ABC" | "ACB";
  t_start?: number;
  t_end?: number;
  num_points?: number;
}

export interface WaveformSeries {
  name: string;
  values: number[];
}

export interface WaveformPlotData {
  t: number[];
  series: WaveformSeries[];
}

export interface WaveformResults {
  waveform_type: WaveformType;
  expression: SymbolicExpression;
  period_s: number | null;
  t_start: number;
  t_end: number;
  dt: number;
  peak_positive: number;
  peak_negative: number;
  peak_to_peak: number;
  mean_value: number;
  rms_value: number;
  crest_factor: number | null;
  form_factor: number | null;
  line_to_line_rms: number | null;
}

export type WaveformResponse = ResponseEnvelope<WaveformResults>;

// ============================================================================
// Signals & Systems: Differential Equation Solver Types
// ============================================================================

export type OdeSolutionType = "symbolic" | "numerical";

export interface LinearForcingInput {
  kind: "preset" | "expression";
  preset?: "zero" | "step" | "impulse" | "ramp" | "sine" | "exp_decay";
  amplitude?: number;
  omega?: number;
  decay?: number;
  expression?: string;
}

export interface LinearOdeInput {
  kind: "linear";
  lhs_coefficients: number[];
  forcing: LinearForcingInput;
  initial_conditions?: number[];
}

export interface TextOdeInput {
  kind: "text";
  equation: string;
  initial_conditions?: number[];
}

export interface DifferentialEquationRequest {
  solution_type: OdeSolutionType;
  ode: LinearOdeInput | TextOdeInput;
  t_start?: number;
  t_end?: number | null;
  num_points?: number;
}

export interface DifferentialEquationPlotData {
  t: number[];
  y: number[];
  dy_dt?: number[];
}

export interface DifferentialEquationResults {
  solution_type_requested: OdeSolutionType;
  solution_type_actual: OdeSolutionType;
  order: number;
  ode_expression: SymbolicExpression;
  symbolic_solution: SymbolicExpression | null;
  characteristic_roots: ComplexNumber[];
  t_start: number;
  t_end: number;
  num_points: number;
  range_source: "user" | "time_constant_estimate" | "default_fixed";
  final_value_in_window: number | null;
  peak_magnitude: number | null;
  peak_at: number | null;
}

export type DifferentialEquationSyncResponse = ResponseEnvelope<DifferentialEquationResults>;
export type DifferentialEquationPostResponse =
  | DifferentialEquationSyncResponse
  | AcceptedJobResponse;

// --- Circuits: Shared Netlist & Thevenin Types ---

export type CircuitMode = "dc" | "ac";

export type CircuitElementType =
  | "resistor"
  | "capacitor"
  | "inductor"
  | "impedance"
  | "voltage_source"
  | "current_source"
  | "vcvs"
  | "vccs"
  | "ccvs"
  | "cccs";

export interface PolarComplex {
  magnitude: number;
  angle_deg: number;
}

export interface ComplexPhasorValue {
  rect: ComplexNumber;
  polar: PolarComplex;
  latex: string;
}

export interface CircuitElement {
  id: string;
  type: CircuitElementType;
  node_p: string;
  node_n: string;
  value?: number;
  phase_deg?: number;
  impedance?: ComplexNumber;
  ctrl_p?: string;
  ctrl_n?: string;
  ctrl_element_id?: string;
  gain?: number;
}

export interface CircuitNetlist {
  mode: CircuitMode;
  frequency_hz?: number;
  elements: CircuitElement[];
}

export interface TheveninRequest {
  netlist: CircuitNetlist;
  terminal_nodes?: [string, string];
  load_element_id?: string;
}

export interface MaxPowerTransferResult {
  achievable: boolean;
  reason: string | null;
  optimal_load_impedance: ComplexPhasorValue | null;
  max_power_w: number | null;
}

export interface LoadAnalysisResult {
  load_element_id: string;
  load_impedance: ComplexPhasorValue | null;
  load_voltage: ComplexPhasorValue;
  load_current: ComplexPhasorValue;
  load_active_power_w: number;
  load_reactive_power_var: number;
  load_apparent_power_va: number;
  efficiency_pct: number | null;
}

export interface TheveninCharacteristicPlotData {
  rl_values: number[];
  power_w: number[];
  voltage_mag_v: number[];
  peak_rl_ohm: number;
  peak_power_w: number;
  operating_rl_ohm: number | null;
  operating_power_w: number | null;
  operating_voltage_mag_v: number | null;
  is_ac: boolean;
}

export interface TheveninResults {
  mode: CircuitMode;
  frequency_hz: number | null;
  terminals: [string, string];
  load_element_id: string | null;
  v_th: ComplexPhasorValue;
  z_th: ComplexPhasorValue | null;
  norton_current: ComplexPhasorValue | null;
  r_th_ohm: number | null;
  x_th_ohm: number | null;
  is_open_circuit: boolean;
  is_short_circuit: boolean;
  max_power_transfer: MaxPowerTransferResult;
  load_analysis: LoadAnalysisResult | null;
  equivalent_expression_latex: string;
  steps: string[];
}

export type TheveninResponse = ResponseEnvelope<TheveninResults>;


