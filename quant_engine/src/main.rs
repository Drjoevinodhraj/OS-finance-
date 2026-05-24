use serde_json;
use std::io::{self, Read};

mod types;
use types::*;

mod markowitz;
mod stats;

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap_or_default();

    // Also accept file argument
    let input = if input.trim().is_empty() {
        let args: Vec<String> = std::env::args().collect();
        if args.len() > 1 {
            std::fs::read_to_string(&args[1]).unwrap_or_default()
        } else {
            input
        }
    } else {
        input
    };

    let cmd: QuantCommand = match serde_json::from_str(&input) {
        Ok(c) => c,
        Err(e) => {
            let result = QuantResult {
                status: "error".to_string(),
                result_type: "parse_error".to_string(),
                weights: None,
                expected_return: None,
                volatility: None,
                sharpe_ratio: None,
                frontier: None,
                risk_contributions: None,
                error: Some(format!("JSON parse error: {}", e)),
            };
            println!("{}", serde_json::to_string(&result).unwrap());
            std::process::exit(1);
        }
    };

    let result = match cmd {
        QuantCommand::Markowitz { expected_returns, covariance, risk_free_rate, target_return } => {
            let rf = risk_free_rate.unwrap_or(0.02);
            match target_return {
                Some(_) => markowitz::target_return_portfolio(&expected_returns, &covariance, target_return.unwrap()),
                None => markowitz::max_sharpe(&expected_returns, &covariance, rf),
            }
        }
        QuantCommand::EfficientFrontier { expected_returns, covariance, num_points } => {
            markowitz::efficient_frontier(&expected_returns, &covariance, num_points.unwrap_or(100))
        }
        QuantCommand::RiskParity { covariance } => {
            markowitz::risk_parity(&covariance)
        }
        QuantCommand::BlackLitterman { market_caps, covariance, risk_aversion, tau, views } => {
            markowitz::black_litterman(&market_caps, &covariance, risk_aversion.unwrap_or(2.5), tau.unwrap_or(0.05), &views)
        }
        QuantCommand::PortfolioStats { weights, expected_returns, covariance, risk_free_rate } => {
            markowitz::portfolio_stats(&weights, &expected_returns, &covariance, risk_free_rate.unwrap_or(0.02))
        }
        QuantCommand::Stats { data } => {
            let s = stats::summary_stats(&data);
            QuantResult {
                status: "ok".to_string(),
                result_type: "stats".to_string(),
                weights: None,
                expected_return: s.get("mean").copied(),
                volatility: s.get("std_dev").copied(),
                sharpe_ratio: None,
                frontier: None,
                risk_contributions: None,
                error: None,
            }
        }
    };

    println!("{}", serde_json::to_string(&result).unwrap());
}
