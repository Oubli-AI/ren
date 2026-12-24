let mut agent = orchestrator()?;
let response = agent
    .invoke("I'm looking for hiking boots for a trip to Patagonia next month")
    .await?;
println!("{response}");
