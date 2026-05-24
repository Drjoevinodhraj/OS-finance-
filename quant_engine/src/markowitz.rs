use crate::types::{FrontierPoint, InvestorView, QuantResult, ViewType};

/// Matrix inversion via Gaussian elimination (no external deps)
fn invert_matrix(m: &[Vec<f64>]) -> Result<Vec<Vec<f64>>, String> {
    let n = m.len();
    if n == 0 || m[0].len() != n {
        return Err("Matrix must be square".to_string());
    }

    // Augmented matrix [A | I]
    let mut aug: Vec<Vec<f64>> = m.iter()
        .enumerate()
        .map(|(i, row)| {
            let mut r = row.clone();
            r.extend(std::iter::repeat(0.0).take(n));
            r[n + i] = 1.0;
            r
        })
        .collect();

    for col in 0..n {
        // Partial pivot
        let mut max_row = col;
        for row in col + 1..n {
            if aug[row][col].abs() > aug[max_row][col].abs() {
                max_row = row;
            }
        }
        if aug[max_row][col].abs() < 1e-15 {
            return Err("Singular matrix".to_string());
        }
        aug.swap(col, max_row);

        let pivot = aug[col][col];
        for j in 0..2 * n {
            aug[col][j] /= pivot;
        }

        for row in 0..n {
            if row != col {
                let factor = aug[row][col];
                for j in 0..2 * n {
                    aug[row][j] -= factor * aug[col][j];
                }
            }
        }
    }

    // Extract inverse
    Ok(aug.iter()
        .map(|row| row[n..].to_vec())
        .collect())
}

fn mat_vec_mul(m: &[Vec<f64>], v: &[f64]) -> Vec<f64> {
    let n = m.len();
    (0..n).map(|i| {
        m[i].iter().zip(v.iter()).map(|(a, b)| a * b).sum()
    }).collect()
}

fn vec_dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b.iter()).map(|(x, y)| x * y).sum()
}

fn vec_sum(v: &[f64]) -> f64 {
    v.iter().sum()
}

fn vec_scalar_mul(v: &[f64], s: f64) -> Vec<f64> {
    v.iter().map(|x| x * s).collect()
}

fn vec_add(a: &[f64], b: &[f64]) -> Vec<f64> {
    a.iter().zip(b.iter()).map(|(x, y)| x + y).collect()
}

fn vec_sub(a: &[f64], b: &[f64]) -> Vec<f64> {
    a.iter().zip(b.iter()).map(|(x, y)| x - y).collect()
}

fn vec_div(a: &[f64], b: &[f64]) -> Vec<f64> {
    a.iter().zip(b.iter()).map(|(x, y)| x / y).collect()
}

fn compute_portfolio_stats(weights: &[f64], mu: &[f64], sigma: &[Vec<f64>]) -> (f64, f64, f64) {
    let port_return = vec_dot(weights, mu);
    let temp = mat_vec_mul(sigma, weights);
    let port_var = vec_dot(weights, &temp);
    let port_vol = port_var.sqrt();
    (port_return, port_vol, port_var)
}

pub fn max_sharpe(
    expected_returns: &[f64],
    covariance: &[Vec<f64>],
    risk_free_rate: f64,
) -> QuantResult {
    let sigma_inv = match invert_matrix(covariance) {
        Ok(inv) => inv,
        Err(e) => return error_result(&format!("Covariance inversion failed: {}", e)),
    };

    let ones: Vec<f64> = vec![1.0; expected_returns.len()];
    let excess: Vec<f64> = expected_returns.iter().map(|r| r - risk_free_rate).collect();
    let numerator = mat_vec_mul(&sigma_inv, &excess);
    let denominator = vec_dot(&ones, &numerator);

    if denominator.abs() < 1e-12 {
        return error_result("Degenerate portfolio");
    }

    let weights = vec_scalar_mul(&numerator, 1.0 / denominator);
    let (port_return, port_vol, _) = compute_portfolio_stats(&weights, expected_returns, covariance);
    let sharpe = (port_return - risk_free_rate) / port_vol;

    ok_result("markowitz_max_sharpe", Some(weights), port_return, port_vol, sharpe, None, None)
}

pub fn min_variance(
    expected_returns: &[f64],
    covariance: &[Vec<f64>],
) -> QuantResult {
    let sigma_inv = match invert_matrix(covariance) {
        Ok(inv) => inv,
        Err(e) => return error_result(&format!("Covariance inversion failed: {}", e)),
    };

    let ones: Vec<f64> = vec![1.0; expected_returns.len()];
    let numerator = mat_vec_mul(&sigma_inv, &ones);
    let denominator = vec_dot(&ones, &numerator);

    if denominator.abs() < 1e-12 {
        return error_result("Degenerate portfolio");
    }

    let weights = vec_scalar_mul(&numerator, 1.0 / denominator);
    let (port_return, port_vol, _) = compute_portfolio_stats(&weights, expected_returns, covariance);
    let sharpe = port_return / port_vol;

    ok_result("markowitz_min_variance", Some(weights), port_return, port_vol, sharpe, None, None)
}

pub fn target_return_portfolio(
    expected_returns: &[f64],
    covariance: &[Vec<f64>],
    target: f64,
) -> QuantResult {
    let sigma_inv = match invert_matrix(covariance) {
        Ok(inv) => inv,
        Err(e) => return error_result(&format!("Covariance inversion failed: {}", e)),
    };

    let ones: Vec<f64> = vec![1.0; expected_returns.len()];
    let sigma_inv_mu = mat_vec_mul(&sigma_inv, expected_returns);
    let sigma_inv_1 = mat_vec_mul(&sigma_inv, &ones);

    let a = vec_dot(expected_returns, &sigma_inv_mu);
    let b = vec_dot(expected_returns, &sigma_inv_1);
    let c = vec_dot(&ones, &sigma_inv_1);
    let d = a * c - b * b;

    if d.abs() < 1e-12 {
        return error_result("Degenerate constraints");
    }

    let lambda1 = (c * target - b) / d;
    let lambda2 = (a - b * target) / d;

    let weights = vec_add(
        &vec_scalar_mul(&sigma_inv_mu, lambda1),
        &vec_scalar_mul(&sigma_inv_1, lambda2),
    );

    let (port_return, port_vol, _) = compute_portfolio_stats(&weights, expected_returns, covariance);
    let sharpe = port_return / port_vol;

    ok_result("markowitz_target_return", Some(weights), port_return, port_vol, sharpe, None, None)
}

pub fn efficient_frontier(
    expected_returns: &[f64],
    covariance: &[Vec<f64>],
    num_points: usize,
) -> QuantResult {
    let sigma_inv = match invert_matrix(covariance) {
        Ok(inv) => inv,
        Err(e) => return error_result(&format!("Covariance inversion failed: {}", e)),
    };

    let ones: Vec<f64> = vec![1.0; expected_returns.len()];
    let sigma_inv_mu = mat_vec_mul(&sigma_inv, expected_returns);
    let sigma_inv_1 = mat_vec_mul(&sigma_inv, &ones);

    let a = vec_dot(expected_returns, &sigma_inv_mu);
    let b = vec_dot(expected_returns, &sigma_inv_1);
    let c = vec_dot(&ones, &sigma_inv_1);
    let d = a * c - b * b;

    if d.abs() < 1e-12 {
        return error_result("Degenerate constraints");
    }

    // Min return from min variance portfolio
    let min_var_w = vec_div(&sigma_inv_1, &vec_scalar_mul(&ones, c));
    let min_return = vec_dot(&min_var_w, expected_returns);
    let max_return = expected_returns.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let step = (max_return - min_return) / (num_points.max(2) - 1) as f64;

    let mut frontier = Vec::with_capacity(num_points);
    for i in 0..num_points {
        let target = min_return + step * i as f64;
        let lambda1 = (c * target - b) / d;
        let lambda2 = (a - b * target) / d;
        let weights = vec_add(
            &vec_scalar_mul(&sigma_inv_mu, lambda1),
            &vec_scalar_mul(&sigma_inv_1, lambda2),
        );
        let (port_return, port_vol, _) = compute_portfolio_stats(&weights, expected_returns, covariance);
        frontier.push(FrontierPoint {
            expected_return: port_return,
            volatility: port_vol,
            sharpe_ratio: port_return / port_vol,
        });
    }

    QuantResult {
        status: "ok".to_string(),
        result_type: "efficient_frontier".to_string(),
        weights: None,
        expected_return: None,
        volatility: None,
        sharpe_ratio: None,
        frontier: Some(frontier),
        risk_contributions: None,
        error: None,
    }
}

pub fn risk_parity(covariance: &[Vec<f64>]) -> QuantResult {
    let n = covariance.len();
    if n == 0 {
        return error_result("Empty covariance matrix");
    }

    // Iterative risk parity optimization
    let mut weights = vec![1.0 / n as f64; n];

    for _iter in 0..200 {
        let port_var = vec_dot(&weights, &mat_vec_mul(covariance, &weights));
        if port_var < 1e-15 {
            break;
        }

        let marginal = mat_vec_mul(covariance, &weights);
        let risk_contributions: Vec<f64> = weights.iter()
            .zip(marginal.iter())
            .map(|(w, m)| w * m / port_var)
            .collect();

        let target = 1.0 / n as f64;
        let mut changed = false;
        for i in 0..n {
            let adj = (target / risk_contributions[i]).sqrt();
            if (adj - 1.0).abs() > 1e-6 {
                weights[i] *= adj;
                changed = true;
            }
        }

        if !changed {
            break;
        }

        let sum: f64 = weights.iter().sum();
        for w in &mut weights {
            *w /= sum;
        }
    }

    let (port_return, port_vol, _) = compute_portfolio_stats(&weights, &vec![0.0; n], covariance);
    let risk_contributions: Vec<f64> = {
        let marginal = mat_vec_mul(covariance, &weights);
        let port_var = vec_dot(&weights, &marginal);
        if port_var > 0.0 {
            weights.iter().zip(marginal.iter()).map(|(w, m)| w * m / port_var).collect()
        } else {
            vec![1.0 / n as f64; n]
        }
    };

    QuantResult {
        status: "ok".to_string(),
        result_type: "risk_parity".to_string(),
        weights: Some(weights),
        expected_return: Some(port_return),
        volatility: Some(port_vol),
        sharpe_ratio: Some(0.0),
        frontier: None,
        risk_contributions: Some(risk_contributions),
        error: None,
    }
}

pub fn black_litterman(
    market_caps: &[f64],
    covariance: &[Vec<f64>],
    risk_aversion: f64,
    tau: f64,
    views: &[InvestorView],
) -> QuantResult {
    let n = market_caps.len();
    let total_cap: f64 = market_caps.iter().sum();
    let market_weights: Vec<f64> = market_caps.iter().map(|c| c / total_cap).collect();

    // Implied equilibrium returns: Π = λ Σ w_mkt
    let implied_returns = mat_vec_mul(covariance, &vec_scalar_mul(&market_weights, risk_aversion));

    if views.is_empty() {
        // No views → return market portfolio
        let (port_return, port_vol, _) = compute_portfolio_stats(&market_weights, &implied_returns, covariance);
        return ok_result("black_litterman", Some(market_weights), port_return, port_vol, port_return / port_vol, None, None);
    }

    let k = views.len();
    let sigma_inv = match invert_matrix(covariance) {
        Ok(inv) => inv,
        Err(e) => return error_result(&format!("Covariance inversion failed: {}", e)),
    };

    let tau_cov_inv: Vec<Vec<f64>> = invert_matrix(
        &covariance.iter().map(|row| vec_scalar_mul(row, tau)).collect::<Vec<_>>()
    ).unwrap_or_else(|_| sigma_inv.clone());

    // Build pick matrix P (k x n) and view vector Q (k x 1)
    let mut p = vec![vec![0.0; n]; k];
    let mut q = vec![0.0; k];
    let mut omega = vec![vec![0.0; k]; k];

    for (i, view) in views.iter().enumerate() {
        match view.view_type {
            ViewType::Absolute => {
                p[i][view.asset] = 1.0;
            }
            ViewType::Relative => {
                if let Some(asset2) = view.asset2 {
                    p[i][view.asset] = 1.0;
                    p[i][asset2] = -1.0;
                }
            }
        }
        q[i] = view.expected_return;
        omega[i][i] = view.confidence.max(1e-8);
    }

    // ω^(-1)
    let omega_inv: Vec<Vec<f64>> = (0..k).map(|i| {
        (0..k).map(|j| if i == j { 1.0 / omega[i][j] } else { 0.0 }).collect()
    }).collect();

    // P' Ω^(-1)
    let pt = {
        let mut result = vec![vec![0.0; k]; n];
        for i in 0..n {
            for j in 0..k {
                result[i][j] = p[j][i];
            }
        }
        result
    };

    // P' Ω^(-1) Q
    let pt_omega_inv_q = mat_vec_mul(
        &pt.iter().map(|row| {
            (0..k).map(|j| {
                let mut s = 0.0;
                for l in 0..k {
                    s += row[l] * omega_inv[l][j];
                }
                s * q[j]
            }).sum::<f64>()
        }).map(|v| vec![v]).collect::<Vec<_>>(),
        &vec![1.0],
    );

    // Simplified BL: posterior = (τΣ)^(-1) Π + P' Ω^(-1) Q
    let tau_cov_inv_pi = mat_vec_mul(&tau_cov_inv, &implied_returns);

    // Actually, let me compute the full BL posterior more simply:
    // posterior = Π + τ Σ P' (P τ Σ P' + Ω)^(-1) (Q - P Π)
    let p_pi = mat_vec_mul(&p, &implied_returns);
    let diff_q: Vec<f64> = q.iter().zip(p_pi.iter()).map(|(qj, pj)| qj - pj).collect();

    // P τ Σ P' + Ω
    let tau_sigma: Vec<Vec<f64>> = covariance.iter().map(|row| vec_scalar_mul(row, tau)).collect();
    let p_tau_sigma = mat_mul(&p, &tau_sigma);
    let p_tau_sigma_pt = mat_mul(&p_tau_sigma, &pt);
    let adjusted_cov = mat_add(&p_tau_sigma_pt, &omega);

    let adjusted_inv = match invert_matrix(&adjusted_cov) {
        Ok(inv) => inv,
        Err(e) => return error_result(&format!("Adjusted covariance inversion failed: {}", e)),
    };

    // τ Σ P' adjusted_inv diff_q
    let tau_sigma_pt = mat_mul(&tau_sigma, &pt);
    let adjustment = mat_vec_mul(&tau_sigma_pt, &mat_vec_mul(&adjusted_inv, &diff_q));

    let posterior_returns: Vec<f64> = implied_returns.iter()
        .zip(adjustment.iter())
        .map(|(pi, adj)| pi + adj)
        .collect();

    // Use original covariance (posterior covariance computation is complex;
    // for CLI MVP we use the prior covariance matrix)
    let post_cov = covariance.to_vec();

    // Optimize with posterior
    let sigma_inv_post = match invert_matrix(&post_cov) {
        Ok(inv) => inv,
        Err(_) => sigma_inv.clone(),
    };
    let ones: Vec<f64> = vec![1.0; n];
    let excess: Vec<f64> = posterior_returns.iter().map(|r| r - 0.02).collect();
    let numerator = mat_vec_mul(&sigma_inv_post, &excess);
    let denominator = vec_dot(&ones, &numerator);

    let weights = if denominator.abs() > 1e-12 {
        vec_scalar_mul(&numerator, 1.0 / denominator)
    } else {
        market_weights.clone()
    };

    let (port_return, port_vol, _) = compute_portfolio_stats(&weights, &posterior_returns, &post_cov);
    let sharpe = (port_return - 0.02) / port_vol;

    ok_result("black_litterman", Some(weights), port_return, port_vol, sharpe, None, None)
}

pub fn portfolio_stats(
    weights: &[f64],
    expected_returns: &[f64],
    covariance: &[Vec<f64>],
    risk_free_rate: f64,
) -> QuantResult {
    let (port_return, port_vol, port_var) = compute_portfolio_stats(weights, expected_returns, covariance);
    let sharpe = if port_vol > 0.0 { (port_return - risk_free_rate) / port_vol } else { 0.0 };

    let marginal = mat_vec_mul(covariance, weights);
    let risk_contributions: Vec<f64> = if port_var > 0.0 {
        weights.iter().zip(marginal.iter()).map(|(w, m)| w * m / port_var).collect()
    } else {
        vec![0.0; weights.len()]
    };

    ok_result("portfolio_stats", None, port_return, port_vol, sharpe, Some(risk_contributions), None)
}

// Helpers
fn ok_result(
    result_type: &str,
    weights: Option<Vec<f64>>,
    expected_return: f64,
    volatility: f64,
    sharpe_ratio: f64,
    risk_contributions: Option<Vec<f64>>,
    frontier: Option<Vec<FrontierPoint>>,
) -> QuantResult {
    QuantResult {
        status: "ok".to_string(),
        result_type: result_type.to_string(),
        weights,
        expected_return: Some(expected_return),
        volatility: Some(volatility),
        sharpe_ratio: Some(sharpe_ratio),
        frontier,
        risk_contributions,
        error: None,
    }
}

fn error_result(msg: &str) -> QuantResult {
    QuantResult {
        status: "error".to_string(),
        result_type: "error".to_string(),
        weights: None,
        expected_return: None,
        volatility: None,
        sharpe_ratio: None,
        frontier: None,
        risk_contributions: None,
        error: Some(msg.to_string()),
    }
}

fn mat_mul(a: &[Vec<f64>], b: &[Vec<f64>]) -> Vec<Vec<f64>> {
    let m = a.len();
    let n = b[0].len();
    let k = b.len();
    if m == 0 || n == 0 || k == 0 { return vec![]; }
    let mut result = vec![vec![0.0; n]; m];
    for i in 0..m {
        for j in 0..n {
            let mut s = 0.0;
            for l in 0..k {
                s += a[i][l] * b[l][j];
            }
            result[i][j] = s;
        }
    }
    result
}

fn mat_add(a: &[Vec<f64>], b: &[Vec<f64>]) -> Vec<Vec<f64>> {
    a.iter().zip(b.iter()).map(|(ra, rb)| {
        ra.iter().zip(rb.iter()).map(|(x, y)| x + y).collect()
    }).collect()
}
