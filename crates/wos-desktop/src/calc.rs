/// Pure-Rust recursive-descent scientific & programmer expression evaluator for wOS Calc.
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

pub fn format_bases(val: f64) -> (String, String, String) {
    if !val.is_finite() || val.abs() > 9.0e15 {
        return ("—".into(), "—".into(), "—".into());
    }
    let n = val.trunc() as i64;
    if n < 0 {
        (format!("-0x{:X}", -n), format!("-0o{:o}", -n), format!("-0b{:b}", -n))
    } else {
        (format!("{:X}", n), format!("{:o}", n), format!("{:b}", n))
    }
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
    let mut left = parse_power(b, pos)?;
    while *pos < b.len() && (b[*pos] == b'*' || b[*pos] == b'/' || b[*pos] == b'%') {
        let op = b[*pos];
        *pos += 1;
        let right = parse_power(b, pos)?;
        if op == b'*' {
            left *= right;
        } else if op == b'/' {
            if right == 0.0 {
                return Err("Division by zero".to_string());
            }
            left /= right;
        } else {
            if right == 0.0 {
                return Err("Modulo by zero".to_string());
            }
            left %= right;
        }
    }
    Ok(left)
}

fn parse_power(b: &[u8], pos: &mut usize) -> Result<f64, String> {
    let base = parse_unary(b, pos)?;
    if *pos < b.len() && b[*pos] == b'^' {
        *pos += 1;
        let exp = parse_power(b, pos)?;
        return Ok(base.powf(exp));
    }
    Ok(base)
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

    // Named constants and scientific functions
    if *pos < b.len() && b[*pos].is_ascii_alphabetic() {
        let start = *pos;
        while *pos < b.len() && (b[*pos].is_ascii_alphabetic() || b[*pos].is_ascii_digit()) {
            *pos += 1;
        }
        let ident = std::str::from_utf8(&b[start..*pos]).unwrap_or("").to_ascii_lowercase();
        if ident == "pi" {
            return Ok(std::f64::consts::PI);
        }
        if ident == "e" {
            return Ok(std::f64::consts::E);
        }
        if *pos >= b.len() || b[*pos] != b'(' {
            return Err(format!("Unknown identifier '{ident}'"));
        }
        *pos += 1;
        let arg = parse_add_sub(b, pos)?;
        if *pos >= b.len() || b[*pos] != b')' {
            return Err("Missing closing parenthesis for function".to_string());
        }
        *pos += 1;
        return match ident.as_str() {
            "sin" => Ok(arg.to_radians().sin()),
            "cos" => Ok(arg.to_radians().cos()),
            "tan" => Ok(arg.to_radians().tan()),
            "sqrt" => if arg < 0.0 { Err("Negative sqrt".into()) } else { Ok(arg.sqrt()) },
            "abs" => Ok(arg.abs()),
            "ln" => if arg <= 0.0 { Err("Non-positive ln".into()) } else { Ok(arg.ln()) },
            "log" => if arg <= 0.0 { Err("Non-positive log".into()) } else { Ok(arg.log10()) },
            "exp" => Ok(arg.exp()),
            "fact" => {
                if arg < 0.0 || arg > 170.0 {
                    return Err("Factorial out of range".into());
                }
                let n = arg.trunc() as u64;
                let mut acc = 1.0f64;
                for i in 2..=n {
                    acc *= i as f64;
                }
                Ok(acc)
            }
            _ => Err(format!("Unknown function '{ident}'")),
        };
    }

    // Hex / Binary / Octal literals (0xFF, 0b1010, 0o77)
    if *pos + 2 < b.len() && b[*pos] == b'0' && matches!(b[*pos + 1], b'x' | b'X' | b'b' | b'B' | b'o' | b'O') {
        let radix = match b[*pos + 1] {
            b'x' | b'X' => 16,
            b'b' | b'B' => 2,
            _ => 8,
        };
        *pos += 2;
        let start = *pos;
        while *pos < b.len() && (b[*pos] as char).is_digit(radix) {
            *pos += 1;
        }
        if *pos == start {
            return Err("Invalid radix literal".into());
        }
        let s = std::str::from_utf8(&b[start..*pos]).map_err(|e| e.to_string())?;
        return i64::from_str_radix(s, radix).map(|n| n as f64).map_err(|e| e.to_string());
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

    #[test]
    fn test_windows_calc_scientific_and_programmer() {
        assert_eq!(eval_expr("2^10").unwrap(), 1024.0);
        assert_eq!(eval_expr("sqrt(144) + fact(5)").unwrap(), 132.0);
        assert_eq!(eval_expr("0xFF + 0b101").unwrap(), 260.0);
        assert_eq!(format_bases(255.0), ("FF".into(), "377".into(), "11111111".into()));
    }
}
