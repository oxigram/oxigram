use serde::Deserialize;

use super::*;

/// One price portion of a shipping option.
#[derive(Deserialize)]
struct LabeledPriceArg {
    label: String,
    amount: i64,
}

/// One shipping option: its id, title and price portions.
#[derive(Deserialize)]
struct ShippingOptionArg {
    id: String,
    title: String,
    #[serde(default)]
    prices: Vec<LabeledPriceArg>,
}

impl ShippingOptionArg {
    fn into_tl(self) -> tl::enums::ShippingOption {
        tl::enums::ShippingOption::Option(tl::types::ShippingOption {
            id: self.id,
            title: self.title,
            prices: self
                .prices
                .into_iter()
                .map(|price| {
                    tl::enums::LabeledPrice::Price(tl::types::LabeledPrice {
                        label: price.label,
                        amount: price.amount,
                    })
                })
                .collect(),
        })
    }
}

#[pymethods]
impl PyClient {
    /// Answer a shipping query: the options to ship with (`ok`), or the
    /// error to show the user.
    #[pyo3(signature = (
        query_id,
        ok,
        shipping_options: "list[dict[str, Any]] | None" = None,
        error_message = None,
    ))]
    async fn answer_shipping_query(
        &self,
        query_id: i64,
        ok: bool,
        shipping_options: Option<Arg<Vec<ShippingOptionArg>>>,
        error_message: Option<String>,
    ) -> PyResult<bool> {
        let shipping_options = shipping_options.filter(|_| ok).map(|options| {
            options
                .0
                .into_iter()
                .map(ShippingOptionArg::into_tl)
                .collect()
        });
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::SetBotShippingResults {
                query_id,
                error: if ok { None } else { error_message },
                shipping_options,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
