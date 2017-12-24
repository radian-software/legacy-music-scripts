(ns find-unloved.core
  (:require [clj-time.core :as t]
            [clojure.set :as sets]
            [clojure.string :as s]
            [com.github.bdesham.clj-plist :refer [parse-plist]])
  (:gen-class))

(defn mean
  [coll]
  (/ (apply + coll)
     (count coll)))

(defn median
  [xs]
  (let [xs (sort xs)
        cnt (count xs)
        mid (bit-shift-right cnt 1)]
    (if (odd? cnt)
      (nth xs mid)
      (/ (+ (nth xs mid) (nth xs (dec mid))) 2))))

(def factors [60 60 24])
(def units ["second" "minute" "hour" "day"])

(defn format-duration
  [duration]
  (loop [duration (int duration)
         factors factors
         units units]
    (if (or (empty? factors)
            (< duration (first factors)))
      (str duration
           " "
           (first units)
           (if (not= duration 1) "s"))
      (recur (quot duration (first factors))
             (rest factors)
             (rest units)))))

(defn pad-right
  [s length pad & [pad-sep]]
  (if (>= (count s) length)
    s
    (apply str
           (concat s
                   (repeat (if (even? (- length (count s)))
                             2 1)
                           (or pad-sep pad))
                   (repeat (quot (dec (- length (count s))) 2)
                           (str pad (or pad-sep pad)))))))

(def headers
  {:album "Album"
   :median "Median"
   :mean "Mean"})

(def col-sep 5)

(defn find-unloved
  [reversed?]
  (let [now (t/now)
        tracks (->> "/Music/iTunes/iTunes Music Library.xml"
                 (str (System/getProperty "user.home"))
                 parse-plist
                 (#(get % "Tracks"))
                 vals)
        earliest (->> tracks
                   (keep #(get % "Play Date UTC"))
                   t/earliest)
        albums (->> tracks
                 (group-by #(get % "Album"))
                 (map (fn [[album songs]]
                        (let [duration (->> songs
                                         (map #(or (get % "Play Date UTC")
                                                   earliest))
                                         (map #(t/interval % now))
                                         (map t/in-seconds))]
                          {:album album
                           :mean (mean duration)
                           :median (median duration)})))
                 (sort-by (juxt :median :mean))
                 ((if reversed? reverse identity))
                 (map (fn [album]
                        (-> album
                          (update :median format-duration)
                          (update :mean format-duration)))))
        max-lengths (->> headers
                      keys
                      (map #(->> (map % albums)
                              (cons (% headers))
                              (map count)
                              (apply max)
                              (vector %)))
                      (into {}))]
    (->> albums
      (map (fn [{:keys [album median mean]}]
             (str (pad-right album (+ (:album max-lengths) col-sep) "." " ")
                  (pad-right median (+ (:median max-lengths) col-sep) " ")
                  mean)))
      (cons (apply str
                   (apply concat
                          (repeat (:album max-lengths) "-")
                          (repeat (dec col-sep) "-")
                          [" "]
                          (repeat (:median max-lengths) "-")
                          (repeat col-sep " ")
                          (repeat (:mean max-lengths) "-"))))
      (cons (str (pad-right (:album headers) (+ (:album max-lengths) col-sep) " ")
                 (pad-right (:median headers) (+ (:median max-lengths) col-sep) " ")
                 (:mean headers)))
      (s/join \newline)
      println)))

(defn -main
  [& args]
  (find-unloved (= (first args) "--reverse")))
