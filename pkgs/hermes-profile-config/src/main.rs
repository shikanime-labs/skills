//! Applies settings over a Hermes profile's config.yaml and prints the result as JSON.

use std::{env, error::Error, fs, process::ExitCode};

use serde_json::Value;

/// Maps merge key by key. Anything else, lists included, is replaced.
fn merge(base: &mut Value, over: Value) {
    match (base, over) {
        (Value::Object(base), Value::Object(over)) => {
            for (key, value) in over {
                merge(base.entry(key).or_insert(Value::Null), value);
            }
        }
        (base, over) => *base = over,
    }
}

fn render(config: &str, settings: &str) -> Result<String, Box<dyn Error>> {
    let mut config: Value = serde_saphyr::from_str(config)?;
    let settings: Value = serde_json::from_str(settings)?;
    if !config.is_object() || !settings.is_object() {
        return Err("both files must hold a map".into());
    }
    merge(&mut config, settings);
    Ok(serde_json::to_string_pretty(&config)?)
}

fn main() -> ExitCode {
    let paths: Vec<String> = env::args().skip(1).collect();
    let [config, settings] = paths.as_slice() else {
        eprintln!("usage: hermes-profile-config CONFIG_YAML SETTINGS_JSON");
        return ExitCode::from(2);
    };
    let read = |path| fs::read_to_string(path).map_err(|error| format!("{path}: {error}"));
    let result = read(config)
        .and_then(|config| Ok((config, read(settings)?)))
        .map_err(Into::into)
        .and_then(|(config, settings)| render(&config, &settings));
    match result {
        Ok(json) => {
            println!("{json}");
            ExitCode::SUCCESS
        }
        Err(error) => {
            eprintln!("hermes-profile-config: {error}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::render;
    use serde_json::{Value, json};

    fn rendered(config: &str, settings: &str) -> Value {
        serde_json::from_str(&render(config, settings).unwrap()).unwrap()
    }

    #[test]
    fn settings_win_and_the_rest_stays() {
        let config = "a:\n  b: 1\n  c: [x, y]\nd: true # comment\n";
        assert_eq!(
            rendered(config, r#"{"a": {"c": ["z"], "n": null}, "f": {"g": 2}}"#),
            json!({"a": {"b": 1, "c": ["z"], "n": null}, "d": true, "f": {"g": 2}})
        );
    }

    #[test]
    fn a_map_replaces_a_plain_value() {
        assert_eq!(
            rendered("a: 1", r#"{"a": {"b": 2}}"#),
            json!({"a": {"b": 2}})
        );
    }

    #[test]
    fn unusable_files_are_refused() {
        for (config, settings) in [
            ("a: [", "{}"),
            ("- a", "{}"),
            ("a: 1", "[]"),
            ("a: 1\na: 2", "{}"),
        ] {
            assert!(render(config, settings).is_err(), "{config:?} {settings:?}");
        }
    }
}
