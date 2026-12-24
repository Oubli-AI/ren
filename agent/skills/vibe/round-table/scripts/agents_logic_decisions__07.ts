const frustration = response.results.frustration;
if (!frustration) {
  console.log('frustration failed:', response.errors.frustration);
} else if (frustration.kind === 'score') {
  console.log(frustration.value, frustration.probabilities);
}

