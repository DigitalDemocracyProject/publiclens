import {
  AfterViewInit,
  ChangeDetectionStrategy,
  ChangeDetectorRef,
  Component,
  ElementRef,
  Input,
  OnChanges,
  OnDestroy,
  PLATFORM_ID,
  SimpleChanges,
  ViewChild,
  inject,
} from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import {
  Chart,
  ChartConfiguration,
  ChartType,
  Plugin,
  registerables,
} from 'chart.js';
import { ChartSeries } from '../../../../shared/models/survey-results.model';

const PALETTE = [
  '#0d9488',
  '#6366f1',
  '#14b8a6',
  '#f59e0b',
  '#ec4899',
  '#3b82f6',
  '#a855f7',
  '#f97316',
  '#22c55e',
  '#0f766e',
  '#8b5cf6',
  '#06b6d4',
];

let chartJsReady = false;
/** Serialize Chart.js constructors — concurrent new Chart() on busy frames drops instances. */
let chartCreateChain: Promise<void> = Promise.resolve();

function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || !window.matchMedia) {
    return false;
  }
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function parseCssColor(input: string): { r: number; g: number; b: number } | null {
  const raw = String(input || '').trim();
  if (!raw) {
    return null;
  }
  if (raw.startsWith('#')) {
    const hex = raw.slice(1);
    if (hex.length === 3) {
      return {
        r: parseInt(hex[0] + hex[0], 16),
        g: parseInt(hex[1] + hex[1], 16),
        b: parseInt(hex[2] + hex[2], 16),
      };
    }
    if (hex.length === 6) {
      const num = parseInt(hex, 16);
      return {
        r: (num >> 16) & 0xff,
        g: (num >> 8) & 0xff,
        b: num & 0xff,
      };
    }
    return null;
  }
  const m = raw.match(
    /rgba?\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)(?:\s*,\s*([0-9.]+))?\s*\)/i,
  );
  if (!m) {
    return null;
  }
  return {
    r: Math.round(Number(m[1])),
    g: Math.round(Number(m[2])),
    b: Math.round(Number(m[3])),
  };
}

function colorAtIndex(background: unknown, index: number, fallback: string): string {
  if (Array.isArray(background)) {
    const value = background[index];
    return typeof value === 'string' && value ? value : fallback;
  }
  if (typeof background === 'string' && background) {
    return background;
  }
  return fallback;
}

function roundedRectPath(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
): void {
  const radius = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.arcTo(x + w, y, x + w, y + h, radius);
  ctx.arcTo(x + w, y + h, x, y + h, radius);
  ctx.arcTo(x, y + h, x, y, radius);
  ctx.arcTo(x, y, x + w, y, radius);
  ctx.closePath();
}

/**
 * Lightweight "● You" pill above the logged-in user's selected bar(s).
 * Colour matches the corresponding bar from the existing chart palette.
 */
const yourAnswerFlagPlugin: Plugin = {
  id: 'yourAnswerFlag',
  afterDatasetsDraw(chart) {
    const opts = chart.options.plugins as
      | { yourAnswerFlag?: { indexes?: number[] } }
      | undefined;
    const indexes = opts?.yourAnswerFlag?.indexes || [];
    if (!indexes.length) {
      return;
    }
    const type = (chart.config as { type?: string }).type;
    if (type !== 'bar') {
      return;
    }
    const meta = chart.getDatasetMeta(0);
    if (!meta?.data?.length) {
      return;
    }
    const dataset = chart.data.datasets?.[0];
    const { ctx, chartArea } = chart;
    if (!chartArea) {
      return;
    }

    const label = 'You';
    const pillH = 18;
    const padX = 7;
    const gapAboveBar = 10;
    const dotR = 2.5;
    const gapDotText = 5;

    ctx.save();
    ctx.font = '600 0.68rem Inter, system-ui, sans-serif';
    ctx.textBaseline = 'middle';

    for (const index of indexes) {
      const el = meta.data[index] as { x?: number; y?: number } | undefined;
      if (!el) {
        continue;
      }
      const x = Number(el.x);
      const barTop = Number(el.y);
      if (!Number.isFinite(x) || !Number.isFinite(barTop)) {
        continue;
      }

      const barColor = colorAtIndex(
        dataset?.backgroundColor,
        index,
        PALETTE[index % PALETTE.length],
      );
      const rgb = parseCssColor(barColor) || parseCssColor(PALETTE[0])!;
      const fill = `rgba(${rgb.r}, ${rgb.g}, ${rgb.b}, 0.14)`;
      const stroke = `rgba(${rgb.r}, ${rgb.g}, ${rgb.b}, 0.45)`;
      const accent = `rgb(${rgb.r}, ${rgb.g}, ${rgb.b})`;
      const text = `rgb(${Math.round(rgb.r * 0.68)}, ${Math.round(rgb.g * 0.68)}, ${Math.round(rgb.b * 0.68)})`;

      const textW = ctx.measureText(label).width;
      const contentW = dotR * 2 + gapDotText + textW;
      const pillW = Math.ceil(contentW + padX * 2);
      const pillX = Math.round(x - pillW / 2);
      // Sit in the reserved top padding so the pill never overlaps the bar.
      const pillY = Math.max(2, Math.round(barTop - gapAboveBar - pillH));
      const midY = pillY + pillH / 2;

      roundedRectPath(ctx, pillX, pillY, pillW, pillH, 999);
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = 1;
      ctx.stroke();

      const contentLeft = pillX + padX;
      const dotX = contentLeft + dotR;
      ctx.beginPath();
      ctx.fillStyle = accent;
      ctx.arc(dotX, midY, dotR, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = text;
      ctx.textAlign = 'left';
      ctx.fillText(label, contentLeft + dotR * 2 + gapDotText, midY + 0.5);
    }
    ctx.restore();
  },
};

const centerLabelPlugin: Plugin = {
  id: 'centerLabel',
  afterDraw(chart) {
    const opts = chart.options.plugins as
      | { centerLabel?: { mode?: string; total?: number } }
      | undefined;
    const center = opts?.centerLabel;
    if (!center?.mode || center.mode === 'none') {
      return;
    }
    const type = (chart.config as { type?: string }).type;
    if (type !== 'doughnut' && type !== 'pie') {
      return;
    }
    const dataset = chart.data.datasets?.[0];
    const values = (dataset?.data || []).map((v) => Number(v) || 0);
    const dataTotal = values.reduce((sum, n) => sum + n, 0);
    if (dataTotal <= 0) {
      return;
    }
    const { ctx, chartArea } = chart;
    if (!chartArea) {
      return;
    }
    const x = (chartArea.left + chartArea.right) / 2;
    const y = (chartArea.top + chartArea.bottom) / 2;
    const main =
      center.mode === 'total'
        ? String(center.total != null ? center.total : dataTotal)
        : `${Math.round((Math.max(...values) / dataTotal) * 1000) / 10}%`;
    const sub = center.mode === 'total' ? 'respondents' : 'top share';

    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#0f766e';
    ctx.font = '700 1.35rem Inter, Roboto, sans-serif';
    ctx.fillText(main, x, y - 8);
    ctx.fillStyle = '#64748b';
    ctx.font = '600 0.68rem Inter, Roboto, sans-serif';
    ctx.fillText(sub, x, y + 14);
    ctx.restore();
  },
};

@Component({
  selector: 'app-analytics-chart',
  standalone: false,
  templateUrl: './analytics-chart.component.html',
  styleUrl: './analytics-chart.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
  // Avoid empty SSR shells — recreate charts fully on the client.
  host: { ngSkipHydration: 'true' },
})
export class AnalyticsChartComponent implements AfterViewInit, OnChanges, OnDestroy {
  private readonly platformId = inject(PLATFORM_ID);
  private readonly cdr = inject(ChangeDetectorRef);
  private readonly browser = isPlatformBrowser(this.platformId);
  private chart?: Chart;
  private viewReady = false;
  private renderedKey = '';
  private scheduledKey = '';
  private renderTimer: ReturnType<typeof setTimeout> | null = null;
  private watchdogTimer: ReturnType<typeof setInterval> | null = null;
  private hasAnimatedKey = '';
  private retryCount = 0;
  private renderToken = 0;

  @ViewChild('canvas') canvasRef?: ElementRef<HTMLCanvasElement>;

  @Input() series: ChartSeries | null | undefined;
  @Input() height = 300;
  @Input() yAxisLabel = '';
  @Input() valueAsPercent = false;
  @Input() showLegend = true;
  @Input() centerPercent = false;
  @Input() centerMode: 'none' | 'total' | 'topShare' = 'none';
  @Input() centerTotal: number | null = null;
  @Input() fullLabels: string[] | null = null;
  @Input() percentages: number[] | null = null;
  /** Bar indexes for the logged-in user's selected answers (empty when N/A). */
  @Input() myAnswerIndexes: number[] | null = null;
  @Input() ariaLabel = 'Analytics chart';

  renderError = '';

  ngAfterViewInit(): void {
    if (!this.browser) {
      return;
    }
    this.ensureChartJs();
    this.viewReady = true;
    this.scheduleRender(true);
    this.watchdogTimer = setInterval(() => {
      if (!this.seriesHasPlottableData(this.series)) {
        return;
      }
      const canvas = this.canvasRef?.nativeElement;
      const live = canvas ? Chart.getChart(canvas) : undefined;
      if (!live) {
        this.renderedKey = '';
        this.scheduledKey = '';
        this.scheduleRender(true);
      }
    }, 700);
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (!this.browser) {
      return;
    }
    if (
      changes['series'] ||
      changes['valueAsPercent'] ||
      changes['showLegend'] ||
      changes['centerPercent'] ||
      changes['centerMode'] ||
      changes['centerTotal'] ||
      changes['fullLabels'] ||
      changes['percentages'] ||
      changes['myAnswerIndexes']
    ) {
      const key = this.lightKey();
      if (this.chart && key === this.renderedKey) {
        return;
      }
      if (changes['series'] && !changes['series'].firstChange) {
        this.hasAnimatedKey = '';
      }
      this.scheduleRender(true);
    }
  }

  ngOnDestroy(): void {
    if (this.renderTimer != null) {
      clearTimeout(this.renderTimer);
    }
    if (this.watchdogTimer != null) {
      clearInterval(this.watchdogTimer);
      this.watchdogTimer = null;
    }
    this.renderToken += 1;
    this.destroyChart();
  }

  get hasData(): boolean {
    return this.seriesHasPlottableData(this.series);
  }

  private ensureChartJs(): void {
    if (chartJsReady) {
      return;
    }
    Chart.register(...registerables, centerLabelPlugin, yourAnswerFlagPlugin);
    chartJsReady = true;
  }

  private normalizedMyAnswerIndexes(): number[] {
    const raw = this.myAnswerIndexes || [];
    return [...new Set(raw.filter((n) => Number.isInteger(n) && n >= 0))];
  }

  private seriesHasPlottableData(series: ChartSeries | null | undefined): boolean {
    if (!series?.labels?.length || !series.datasets?.length) {
      return false;
    }
    return series.datasets.some(
      (ds) => Array.isArray(ds.data) && ds.data.some((v) => Number(v) > 0),
    );
  }

  private resolvedCenterMode(): 'none' | 'total' | 'topShare' {
    if (this.centerMode !== 'none') {
      return this.centerMode;
    }
    return this.centerPercent ? 'topShare' : 'none';
  }

  private scheduleRender(resetRetry = false): void {
    if (!this.browser) {
      return;
    }
    const key = this.lightKey();
    if (this.chart && key === this.renderedKey) {
      return;
    }
    if (this.renderTimer != null && this.scheduledKey === key) {
      return;
    }
    if (resetRetry) {
      this.retryCount = 0;
    }
    if (this.renderTimer != null) {
      clearTimeout(this.renderTimer);
    }
    this.scheduledKey = key;
    // Stagger slightly so many sibling charts do not construct in one frame.
    const stagger = Math.abs(this.simpleHash(this.ariaLabel || 'chart')) % 6;
    this.renderTimer = setTimeout(() => {
      this.renderTimer = null;
      this.render();
    }, 16 + stagger * 24);
  }

  private simpleHash(value: string): number {
    let h = 0;
    for (let i = 0; i < value.length; i += 1) {
      h = (h * 31 + value.charCodeAt(i)) | 0;
    }
    return h;
  }

  private destroyChart(): void {
    try {
      const canvas = this.canvasRef?.nativeElement;
      const attached = canvas ? Chart.getChart(canvas) : undefined;
      if (attached) {
        attached.destroy();
      } else {
        this.chart?.destroy();
      }
    } catch {
      /* ignore */
    }
    this.chart = undefined;
  }

  private lightKey(): string {
    const s = this.series;
    if (!s) {
      return '';
    }
    const dataSig = (s.datasets || [])
      .map((ds) => `${ds.label || ''}:${(ds.data || []).join(',')}`)
      .join('|');
    return [
      s.chartType,
      (s.labels || []).join(','),
      dataSig,
      this.valueAsPercent ? '1' : '0',
      this.showLegend ? '1' : '0',
      this.resolvedCenterMode(),
      String(this.centerTotal ?? ''),
      (this.fullLabels || []).join(','),
      (this.percentages || []).join(','),
      this.normalizedMyAnswerIndexes().join(','),
    ].join('::');
  }

  private shortLabel(label: string, max = 16): string {
    const t = String(label || '').trim();
    if (t.length <= max) {
      return t;
    }
    return `${t.slice(0, max - 1)}…`;
  }

  private render(): void {
    if (!this.browser || !this.viewReady) {
      return;
    }

    this.ensureChartJs();
    this.renderError = '';

    if (!this.seriesHasPlottableData(this.series)) {
      this.destroyChart();
      this.renderedKey = '';
      this.scheduledKey = '';
      this.cdr.markForCheck();
      return;
    }

    const canvas = this.canvasRef?.nativeElement;
    if (!canvas) {
      if (this.retryCount < 20) {
        this.retryCount += 1;
        this.renderTimer = setTimeout(() => {
          this.renderTimer = null;
          this.render();
        }, 40);
      }
      return;
    }

    // Avoid building while the host is still collapsed to 1px (hidden empty state).
    const wrap = canvas.parentElement;
    if (
      !wrap ||
      wrap.classList.contains('chart-canvas-wrap--hidden') ||
      wrap.clientWidth < 8
    ) {
      if (this.retryCount < 20) {
        this.retryCount += 1;
        this.cdr.markForCheck();
        this.renderTimer = setTimeout(() => {
          this.renderTimer = null;
          this.render();
        }, 50);
      }
      return;
    }

    const key = this.lightKey();
    if (Chart.getChart(canvas) && key === this.renderedKey) {
      this.chart = Chart.getChart(canvas);
      return;
    }

    const token = ++this.renderToken;
    const series = this.series!;
    const rawType = (series.chartType || '').toLowerCase();
    const stacked = rawType === 'stacked_bar';
    const chartType = this.mapChartType(
      rawType === 'horizontal_bar' ? 'bar' : series.chartType,
    );
    const isRing = chartType === 'doughnut' || chartType === 'pie';
    const asPercent =
      this.valueAsPercent ||
      stacked ||
      (series.valueUnit || '').toLowerCase() === 'percentage';

    const fullLabels = this.fullLabels?.length ? this.fullLabels : series.labels;
    const axisLabels = isRing
      ? series.labels
      : series.labels.map((l) => this.shortLabel(l));

    const colors = series.labels.map((_, i) => PALETTE[i % PALETTE.length]);
    const hoverColors = colors.map((c) => this.darken(c, 0.14));
    const counts = (series.datasets[0]?.data || []).map((v) => Number(v) || 0);
    const countTotal = counts.reduce((sum, n) => sum + n, 0);

    const topIndex =
      !isRing && counts.length ? counts.indexOf(Math.max(...counts)) : -1;

    const datasets = series.datasets.map((ds, index) => {
      const perCategory = isRing || (chartType === 'bar' && !stacked);
      const borderWidths =
        perCategory && !isRing
          ? counts.map((_, i) => (i === topIndex ? 3 : 0))
          : isRing
            ? 3
            : 0;
      const borderColors =
        perCategory && !isRing
          ? counts.map((_, i) =>
              i === topIndex ? '#0f172a' : 'rgba(255,255,255,0)',
            )
          : '#ffffff';
      return {
        label: ds.label || `Series ${index + 1}`,
        data: (ds.data || []).map((v) => Number(v) || 0),
        backgroundColor: perCategory ? colors : PALETTE[index % PALETTE.length],
        hoverBackgroundColor: perCategory
          ? hoverColors
          : this.darken(PALETTE[index % PALETTE.length], 0.14),
        borderColor: borderColors,
        borderWidth: borderWidths,
        borderRadius: chartType === 'bar' && !stacked ? 8 : 0,
        borderSkipped: false as const,
        stack: stacked ? 'stack' : undefined,
        hoverOffset: isRing ? 12 : 0,
        maxBarThickness: 52,
      };
    });

    const animate = !prefersReducedMotion() && this.hasAnimatedKey !== key;

    const myIndexes = this.normalizedMyAnswerIndexes();

    const options: Record<string, unknown> = {
      responsive: true,
      maintainAspectRatio: false,
      animation: animate ? { duration: 750, easing: 'easeOutQuart' } : false,
      interaction: { mode: 'nearest', intersect: true },
      layout: myIndexes.length
        ? { padding: { top: 34, right: 8, left: 4 } }
        : { padding: { top: 4 } },
      plugins: {
        yourAnswerFlag: {
          indexes: !isRing ? myIndexes : [],
        },
        legend: {
          display: this.showLegend,
          position: 'bottom',
          labels: {
            boxWidth: 12,
            boxHeight: 12,
            padding: 12,
            font: { size: 11 },
            color: '#475569',
            generateLabels: (chart: Chart) => {
              const data = chart.data;
              const ds = data.datasets[0];
              if (!ds?.data || !data.labels?.length) {
                return [];
              }
              const bg = ds.backgroundColor;
              return data.labels.map((label: unknown, i: number) => {
                const value = Number(ds.data[i] || 0);
                const pct =
                  countTotal > 0
                    ? Math.round((value / countTotal) * 1000) / 10
                    : 0;
                const full = fullLabels[i] || String(label);
                return {
                  text: isRing
                    ? `${full} — ${value} (${pct}%)`
                    : String(label),
                  fillStyle: Array.isArray(bg)
                    ? String(bg[i])
                    : String(bg ?? PALETTE[i % PALETTE.length]),
                  strokeStyle: '#fff',
                  lineWidth: 1,
                  hidden: false,
                  index: i,
                  datasetIndex: 0,
                };
              });
            },
          },
        },
        tooltip: {
          callbacks: {
            title: (items: Array<{ dataIndex?: number; label?: string }>) => {
              const i = items[0]?.dataIndex ?? 0;
              return fullLabels[i] || items[0]?.label || '';
            },
            label: (ctx: { raw?: unknown; dataIndex?: number }) => {
              const value = Number(ctx.raw) || 0;
              if (asPercent) {
                return `${value.toFixed(1)}%`;
              }
              const idx = ctx.dataIndex ?? 0;
              const fromApi = this.percentages?.[idx];
              const pct =
                fromApi != null && Number.isFinite(fromApi)
                  ? Number(fromApi).toFixed(1)
                  : countTotal > 0
                    ? ((value / countTotal) * 100).toFixed(1)
                    : '0.0';
              return `${value} respondents (${pct}%)`;
            },
          },
        },
        ...({
          centerLabel: {
            mode: isRing ? this.resolvedCenterMode() : 'none',
            total: this.centerTotal ?? countTotal,
          },
        } as object),
      },
      scales: isRing
        ? undefined
        : {
            x: {
              stacked,
              grid: { display: false },
              ticks: {
                maxRotation: 40,
                minRotation: 0,
                autoSkip: true,
                font: { size: 10 },
                color: '#64748b',
              },
            },
            y: {
              stacked,
              beginAtZero: true,
              max: asPercent ? 100 : undefined,
              grid: { color: 'rgba(148, 163, 184, 0.18)' },
              ticks: { precision: 0, font: { size: 10 }, color: '#64748b' },
              title: {
                display: true,
                text:
                  this.yAxisLabel || (asPercent ? 'Percentage' : 'Responses'),
                color: '#64748b',
                font: { size: 11 },
              },
            },
          },
    };
    if (isRing) {
      options['cutout'] = '68%';
    }

    const config = {
      type: chartType,
      data: { labels: axisLabels, datasets },
      options,
    } as ChartConfiguration;

    chartCreateChain = chartCreateChain
      .catch(() => undefined)
      .then(() => {
        if (token !== this.renderToken) {
          return;
        }
        try {
          // Always clear any Chart.js instance bound to this canvas.
          const prior = Chart.getChart(canvas);
          if (prior) {
            prior.destroy();
          }
          this.chart = undefined;

          this.chart = new Chart(canvas, config);
          this.renderedKey = key;
          this.scheduledKey = key;
          this.hasAnimatedKey = key;
          this.retryCount = 0;
          this.renderError = '';
          setTimeout(() => {
            if (token === this.renderToken) {
              this.chart?.resize();
            }
          }, 40);
          this.cdr.markForCheck();
        } catch (err) {
          console.error('Analytics chart failed to render', err);
          this.renderError = 'Chart failed to render.';
          this.destroyChart();
          this.renderedKey = '';
          this.cdr.markForCheck();
          if (this.retryCount < 8) {
            this.retryCount += 1;
            this.renderTimer = setTimeout(() => {
              this.renderTimer = null;
              this.scheduleRender();
            }, 80 * this.retryCount);
          }
        }
      });
  }

  private darken(hex: string, amount: number): string {
    const raw = hex.replace('#', '');
    if (raw.length !== 6) {
      return hex;
    }
    const num = parseInt(raw, 16);
    const r = Math.max(0, ((num >> 16) & 0xff) * (1 - amount));
    const g = Math.max(0, ((num >> 8) & 0xff) * (1 - amount));
    const b = Math.max(0, (num & 0xff) * (1 - amount));
    return `rgb(${Math.round(r)}, ${Math.round(g)}, ${Math.round(b)})`;
  }

  private mapChartType(type: string): ChartType {
    switch ((type || '').toLowerCase()) {
      case 'pie':
        return 'pie';
      case 'donut':
      case 'doughnut':
        return 'doughnut';
      case 'line':
        return 'line';
      case 'horizontal_bar':
      case 'stacked_bar':
      case 'bar':
      default:
        return 'bar';
    }
  }
}
