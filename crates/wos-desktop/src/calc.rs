/// Pure-Rust recursive-descent arithmetic expression evaluator for the wOS Calculator app.
pub fn eval_expr(input: &str) -> Result<f64, String> {
    let bytes: Vec<u8> = input
        .bytes()
        .filter(|b| !b.is_ascii_whitespace())
        .collect();
    if bytes.is_empty() {
        return Err("Empty expression".to_string());
    }
    let mut pos = 0usize;
    let val = parse_add_sub(&bytes, &mut pos)?;
    if pos != bytes.len() {
        return Err(format!("Unexpected token at position {pos}"));
    }
    if !val.is_finite() {
        return Err("Result is not finite".to_string());
    }
    Ok(val)
}

fn parse_add_sub(b: &[u8], pos: &mut usize) -> Result<f64, String> {
    let mut left = parse_mul_div(b, pos)?;
    while *pos < b.len() && (b[*pos] == b'+' || b[*pos] == b'-') {
        let op = b[*pos];
        *pos += 1;
        let right = parse_mul_div(b, pos)?;
        left = if op == b'+' { left + right } else { left - right };
    }
    Ok(left)
}

fn parse_mul_div(b: &[u8], pos: &mut usize) -> Result<f64, String> {
    let mut left = parse_unary(b, pos)?;
    while *pos < b.len() && (b[*pos] == b'*' || b[*pos] == b'/') {
        let op = b[*pos];
        *pos += 1;
        let right = parse_unary(b, pos)?;
        if op == b'*' {
            left *= right;
        } else {
            if right == 0.0 {
                return Err("Division by zero".to_string());
            }
            left /= right;
        }
    }
    Ok(left)
}

fn parse_unary(b: &[u8], pos: &mut usize) -> Result<f64, String> {
    if *pos < b.len() && b[*pos] == b'-' {
        *pos += 1;
        return Ok(-parse_unary(b, pos)?);
    }
    if *pos < b.len() && b[*pos] == b'+' {
        *pos += 1;
        return parse_unary(b, pos);
    }
    parse_primary(b, pos)
}

fn parse_primary(b: &[u8], pos: &mut usize) -> Result<f64, String> {
    if *pos < b.len() && b[*pos] == b'(' {
        *pos += 1;
        let v = parse_add_sub(b, pos)?;
        if *pos >= b.len() || b[*pos] != b')' {
            return Err("Missing closing parenthesis".to_string());
        }
        *pos += 1;
        return Ok(v);
    }
    let start = *pos;
    let mut has_dot = false;
    while *pos < b.len() && (b[*pos].is_ascii_digit() || (b[*pos] == b'.' && !has_dot)) {
        if b[*pos] == b'.' {
            has_dot = true;
        }
        *pos += 1;
    }
    if *pos == start {
        return Err(format!("Expected number at position {}", *pos));
    }
    let num_str = std::str::from_utf8(&b[start..*pos]).map_err(|e| e.to_string())?;
    num_str.parse::<f64>().map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_calc_precedence_and_parens() {
        assert_eq!(eval_expr("4096 * 2").unwrap(), 8192.0);
        assert_eq!(eval_expr("2 + 3 * 4").unwrap(), 14.0);
        assert_eq!(eval_expr("(2 + 3) * 4").unwrap(), 20.0);
        assert_eq!(eval_expr("-5 + 12.5").unwrap(), 7.5);
        assert!(eval_expr("10 / 0").is_err());
        assert!(eval_expr("2 + bad").is_err());
    }
}
