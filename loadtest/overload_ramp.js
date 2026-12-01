import http from "k6/http";
import { check } from "k6";


const BASE_URL = __ENV.BASE_URL || "http://localhost";

const BOOK_COUNT = Number(
    __ENV.BOOK_COUNT || 20000
);

const LOCATION_COUNT = Number(
    __ENV.LOCATION_COUNT || 10
);


export const options = {

    scenarios: {

        overload_ramp: {

            executor: "ramping-arrival-rate",

            startRate: 25,

            timeUnit: "1s",

            preAllocatedVUs: 100,

            maxVUs: 1000,

            stages: [

                {
                    target: 100,
                    duration: "30s"
                },

                {
                    target: 250,
                    duration: "30s"
                },

                {
                    target: 500,
                    duration: "30s"
                },

                {
                    target: 750,
                    duration: "30s"
                },

                {
                    target: 1000,
                    duration: "30s"
                },

                {
                    target: 0,
                    duration: "20s"
                }

            ]
        }
    },

    thresholds: {

        http_req_failed: [
            "rate<0.20"
        ]

    }
};


export default function () {

    const bookId = (
        Math.floor(Math.random() * BOOK_COUNT) + 1
    );

    const locationId = (
        Math.floor(Math.random() * LOCATION_COUNT) + 1
    );

    const payload = JSON.stringify({

        idempotency_key: (
            `overload-${__VU}-${__ITER}-${Date.now()}`
        ),

        location_id: locationId,

        book_id: bookId,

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

        "request handled": (r) => (
            r.status === 201 ||
            r.status === 409
        )

    });
}
