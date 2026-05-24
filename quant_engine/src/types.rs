use serde::{Deserialize, Serialize};

#[derive(Debug, Deserialize)]
#[serde(tag = "command")]
pub enum QuantCommand {
    #[serde(rename = "markowitz")]
    Markowitz {
        expected_returns: Vec<f64>,
        covariance: Vec<Vec<f64>>,
        risk_free_rate: Option<f64>,
        target_return: Option<f64>,
    },
    #[serde(rename = "efficient_frontier")]
    EfficientFrontier {
        expected_returns: Vec<f64>,
        covariance: Vec<Vec<f64>>,
        num_points: Option<usize>,
    },
    #[serde(rename = "risk_parity")]
    RiskParity {
        covariance: Vec<Vec<f64>>,
    },
    #[serde(rename = "black_litterman")]
    BlackLitterman {
        market_caps: Vec<f64>,
        covariance: Vec<Vec<f64>>,
        risk_aversion: Option<f64>,
        tau: Option<f64>,
        views: Vec<InvestorView>,
    },
    #[serde(rename = "portfolio_stats")]
    PortfolioStats {
        weights: Vec<f64>,
        expected_returns: Vec<f64>,
        covariance: Vec<Vec<f64>>,
        risk_free_rate: Option<f64>,
    },
    #[serde(rename = "stats")]
    Stats {
        data: Vec<f64>,
    },
}

#[derive(Debug, Deserialize)]
pub struct InvestorView {
    pub asset: usize,
    pub asset2: Option<usize>,
    pub view_type: ViewType,
    pub expected_return: f64,
    pub confidence: f64,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum ViewType {
    Absolute,
    Relative,
}

#[derive(Debug, Serialize)]
pub struct QuantResult {
    pub status: String,
    pub result_type: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub weights: Option<Vec<f64>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub expected_return: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub volatility: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub sharpe_ratio: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub frontier: Option<Vec<FrontierPoint>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub risk_contributions: Option<Vec<f64>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
}

#[derive(Debug, Serialize)]
pub struct FrontierPoint {
    pub expected_return: f64,
    pub volatility: f64,
    pub sharpe_ratio: f64,
}
