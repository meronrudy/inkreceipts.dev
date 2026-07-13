use std::env;
use std::io::{self, Read};
use std::path::PathBuf;

use inkreceipts_host::{
    compare_input_json, demo_json, doctor_json, gate_input_json, verify_input_json, HostError,
};

fn read_stdin() -> Result<String, HostError> {
    let mut buffer = String::new();
    io::stdin()
        .read_to_string(&mut buffer)
        .map_err(|err| HostError::new("io", format!("failed to read stdin: {err}")))?;
    Ok(buffer)
}

fn arg_or_stdin(value: &str) -> Result<String, HostError> {
    if value == "-" {
        read_stdin()
    } else {
        Ok(value.to_string())
    }
}

fn parse_out_dir(args: &[String]) -> Result<Option<PathBuf>, HostError> {
    let mut index = 0usize;
    while index < args.len() {
        if args[index] == "--out" {
            let value = args
                .get(index + 1)
                .ok_or_else(|| HostError::new("usage", "--out requires a directory path"))?;
            return Ok(Some(PathBuf::from(value)));
        }
        index += 1;
    }
    Ok(None)
}

fn run(args: &[String]) -> Result<String, HostError> {
    let command = args.first().ok_or_else(|| {
        HostError::new(
            "usage",
            "expected a subcommand: demo, gate, verify, compare, doctor",
        )
    })?;
    match command.as_str() {
        "demo" => demo_json(parse_out_dir(&args[1..])?.as_deref()),
        "gate" => {
            let input = args.get(1).ok_or_else(|| {
                HostError::new("usage", "gate requires a request json path or inline json")
            })?;
            gate_input_json(&arg_or_stdin(input)?, parse_out_dir(&args[2..])?.as_deref())
        }
        "verify" => {
            let input = args.get(1).ok_or_else(|| {
                HostError::new(
                    "usage",
                    "verify requires a receipt json path or inline json",
                )
            })?;
            verify_input_json(&arg_or_stdin(input)?)
        }
        "compare" => {
            let left = args
                .get(1)
                .ok_or_else(|| HostError::new("usage", "compare requires a left receipt"))?;
            let right = args
                .get(2)
                .ok_or_else(|| HostError::new("usage", "compare requires a right receipt"))?;
            compare_input_json(&arg_or_stdin(left)?, &arg_or_stdin(right)?)
        }
        "doctor" => doctor_json(),
        other => Err(HostError::new(
            "usage",
            format!("unknown subcommand {other:?}"),
        )),
    }
}

fn main() {
    let args = env::args().skip(1).collect::<Vec<_>>();
    match run(&args) {
        Ok(output) => {
            println!("{output}");
        }
        Err(err) => {
            eprintln!("{err}");
            std::process::exit(1);
        }
    }
}
