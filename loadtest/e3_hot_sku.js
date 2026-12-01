import http from "k6/http";
import { check } from "k6";


const BASE_URL = __ENV.BASE_URL || "http://localhost";

const LOCATION_ID = Number(
    __ENV.LOCATION_ID || 4
);

const BOOK_ID = Number(
    __ENV.BOOK_ID || 1
);


export const options = {

    scenarios: {

        hot_sku: {

            executor: "ramping-arrival-rate",

            startRate: 20,

            timeUnit: "1s",

            preAllocatedVUs: 50,

            maxVUs: 500,

            stages: [
                {
                    target: 50,
                    duration: "30s"
                },
                {
                    target: 100,
                    duration: "30s"
                },
                {
                    target: 200,
                    duration: "30s"
                },
                {
                    target: 400,
                    duration: "30s"
                },
                {
                    target: 0,
                    duration: "15s"
                }
            ]
        }
    },

    thresholds: {

        http_req_failed: [
            "rate<0.10"
        ],

        http_req_duration: [
            "p(95)<1500",
            "p(99)<3000"
        ]
    }
};


export default function () {

    const uniqueKey = (
        `e3-${__VU}-${__ITER}-${Date.now()}`
    );

    const payload = JSON.stringify({

        idempotency_key: uniqueKey,

        location_id: LOCATION_ID,

        book_id: BOOK_ID,

        quantity: 1
    });

    const response = http.post(
        `${BASE_URL}/sales`,
        payload,
        {
            headers: {
                "Content-Type": "application/json"
            }
        }
    );

    check(response, {

        "sale accepted or stock depleted": (r) => (
            r.status === 201 || r.status === 409
        )

    });
}
