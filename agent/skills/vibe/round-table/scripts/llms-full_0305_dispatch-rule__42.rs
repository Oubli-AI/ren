use std::collections::HashMap;

let options = CreateSIPDispatchRuleOptions {
    name: "My dispatch rule".to_owned(),
    attributes: HashMap::from([
        ("<key_name1>".to_owned(), "<value1>".to_owned()),
        ("<key_name2>".to_owned(), "<value2>".to_owned()),
    ]),
    ..Default::default()
};

