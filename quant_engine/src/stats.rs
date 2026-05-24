use std::collections::HashMap;

pub fn mean(data: &[f64]) -> f64 {
    if data.is_empty() { return 0.0; }
    data.iter().sum::<f64>() / data.len() as f64
}

pub fn variance(data: &[f64], ddof: usize) -> f64 {
    if data.len() <= ddof { return 0.0; }
    let m = mean(data);
    let sq_sum: f64 = data.iter().map(|x| (x - m).powi(2)).sum();
    sq_sum / (data.len() - ddof) as f64
}

pub fn std_dev(data: &[f64], ddof: usize) -> f64 {
    variance(data, ddof).sqrt()
}

pub fn skewness(data: &[f64]) -> f64 {
    let n = data.len();
    if n < 3 { return 0.0; }
    let m = mean(data);
    let std = std_dev(data, 1);
    if std == 0.0 { return 0.0; }
    let skew = data.iter().map(|x| ((x - m) / std).powi(3)).sum::<f64>() * n as f64 / ((n - 1) as f64 * (n - 2) as f64);
    skew
}

pub fn kurtosis(data: &[f64]) -> f64 {
    let n = data.len();
    if n < 4 { return 0.0; }
    let m = mean(data);
    let std = std_dev(data, 1);
    if std == 0.0 { return 0.0; }
    let kurt = data.iter().map(|x| ((x - m) / std).powi(4)).sum::<f64>() * n as f64 * (n as f64 + 1.0) / ((n - 1) as f64 * (n - 2) as f64 * (n - 3) as f64)
        - 3.0 * (n as f64 - 1.0).powi(2) / ((n - 2) as f64 * (n - 3) as f64);
    kurt
}

pub fn excess_kurtosis(data: &[f64]) -> f64 {
    kurtosis(data)
}

pub fn median(data: &mut [f64]) -> f64 {
    if data.is_empty() { return 0.0; }
    data.sort_unstable_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let n = data.len();
    if n % 2 == 0 {
        (data[n / 2 - 1] + data[n / 2]) / 2.0
    } else {
        data[n / 2]
    }
}

pub fn quantile(data: &mut [f64], q: f64) -> f64 {
    if data.is_empty() { return 0.0; }
    data.sort_unstable_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let n = data.len();
    let idx = q * (n - 1) as f64;
    let lo = idx.floor() as usize;
    let hi = idx.ceil() as usize;
    if lo == hi { return data[lo]; }
    let frac = idx - lo as f64;
    data[lo] * (1.0 - frac) + data[hi] * frac
}

pub fn min(data: &[f64]) -> f64 {
    data.iter().cloned().fold(f64::INFINITY, f64::min)
}

pub fn max(data: &[f64]) -> f64 {
    data.iter().cloned().fold(f64::NEG_INFINITY, f64::max)
}

pub fn summary_stats(data: &[f64]) -> HashMap<String, f64> {
    let n = data.len() as f64;
    let m = mean(data);
    let var = variance(data, 1);
    let std = var.sqrt();
    let skew = if n >= 3.0 { skewness(data) } else { 0.0 };
    let kurt = if n >= 4.0 { kurtosis(data) } else { 0.0 };
    let mut sorted = data.to_vec();
    let med = median(&mut sorted);
    let q1 = quantile(&mut sorted, 0.25);
    let q3 = quantile(&mut sorted, 0.75);

    let mut map = HashMap::new();
    map.insert("n".to_string(), n);
    map.insert("mean".to_string(), m);
    map.insert("variance".to_string(), var);
    map.insert("std_dev".to_string(), std);
    map.insert("skewness".to_string(), skew);
    map.insert("excess_kurtosis".to_string(), kurt);
    map.insert("min".to_string(), min(data));
    map.insert("max".to_string(), max(data));
    map.insert("median".to_string(), med);
    map.insert("q1".to_string(), q1);
    map.insert("q3".to_string(), q3);
    map.insert("iqr".to_string(), q3 - q1);
    map
}
